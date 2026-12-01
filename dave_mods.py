"""
Dave the Diver — простой переключатель модов.

Как это работает:
  * В папке игры стоит BepInEx (загрузчик модов) и плагин DaveToggles.dll.
  * Это окно пишет файл BepInEx/config/dave_toggles.ini.
  * Плагин раз в полсекунды перечитывает файл, поэтому галочки
    срабатывают прямо во время игры — перезапуск не нужен.

Запуск: python dave_mods.py   (нужен только стандартный Python, без pip)
"""

import json
import os
import shutil
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

APP_DIR = Path(__file__).resolve().parent
PAYLOAD_DIR = APP_DIR / "payload"          # файлы BepInEx + плагин для установки
SETTINGS_FILE = APP_DIR / "settings.json"
DEFAULT_GAME_DIR = r"D:\Steam\steamapps\common\Dave the Diver"
STEAM_APP_ID = "1868140"
GAME_EXE = "DaveTheDiver.exe"

# Ключ в ini -> подпись в окне
MODS = {
    "infinite_oxygen": "Безлимитный кислород",
    "no_weight": "Без веса (нет перегруза)",
    "infinite_ammo": "Бесконечные патроны",
}


# ---------------------------------------------------------------- helpers

def load_settings() -> dict:
    try:
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_settings(data: dict) -> None:
    try:
        SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def read_ini(path: Path) -> dict:
    values = {k: False for k in MODS}
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith(("#", ";")):
                k, v = line.split("=", 1)
                k = k.strip().lower()
                if k in values:
                    values[k] = v.strip().lower() in ("1", "true", "on", "yes")
    except FileNotFoundError:
        pass
    return values


def write_ini(path: Path, values: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(f"{k}={1 if v else 0}\n" for k, v in values.items())
    tmp = path.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)  # атомарно, чтобы игра не прочитала полфайла


def game_running() -> bool:
    if sys.platform != "win32":
        return False
    try:
        out = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {GAME_EXE}", "/NH"],
            capture_output=True, text=True, creationflags=0x08000000,  # без окна консоли
        ).stdout
        return GAME_EXE.lower() in out.lower()
    except Exception:
        return False


# ---------------------------------------------------------------- UI

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Dave the Diver — моды")
        self.resizable(False, False)
        self.settings = load_settings()
        self.game_dir = tk.StringVar(value=self.settings.get("game_dir", DEFAULT_GAME_DIR))
        self.vars = {k: tk.BooleanVar() for k in MODS}

        style = ttk.Style(self)
        try:
            style.theme_use("vista" if sys.platform == "win32" else "clam")
        except tk.TclError:
            pass
        style.configure("Big.TCheckbutton", font=("Segoe UI", 12))
        style.configure("Status.TLabel", font=("Segoe UI", 9))

        pad = {"padx": 12, "pady": 4}

        # Папка игры
        frm_path = ttk.LabelFrame(self, text="Папка игры")
        frm_path.grid(row=0, column=0, sticky="ew", **pad)
        ttk.Entry(frm_path, textvariable=self.game_dir, width=52).grid(row=0, column=0, padx=6, pady=6)
        ttk.Button(frm_path, text="…", width=3, command=self.pick_dir).grid(row=0, column=1, padx=(0, 6))

        # Моды
        frm_mods = ttk.LabelFrame(self, text="Моды (работают сразу, без перезапуска)")
        frm_mods.grid(row=1, column=0, sticky="ew", **pad)
        for i, (key, label) in enumerate(MODS.items()):
            ttk.Checkbutton(frm_mods, text=label, variable=self.vars[key],
                            style="Big.TCheckbutton", command=self.apply).grid(
                row=i, column=0, sticky="w", padx=10, pady=6)

        # Кнопки
        frm_btn = ttk.Frame(self)
        frm_btn.grid(row=2, column=0, sticky="ew", **pad)
        ttk.Button(frm_btn, text="▶ Запустить игру", command=self.launch).pack(side="left")
        ttk.Button(frm_btn, text="Установить / обновить мод", command=self.install).pack(side="left", padx=6)
        self.btn_loader = ttk.Button(frm_btn, text="", command=self.toggle_loader)
        self.btn_loader.pack(side="left")

        # Статус
        self.status = ttk.Label(self, text="", style="Status.TLabel", justify="left")
        self.status.grid(row=3, column=0, sticky="w", padx=14, pady=(2, 10))

        self.game_dir.trace_add("write", lambda *_: self.on_dir_changed())
        self.on_dir_changed()
        self.refresh_status()

    # --- пути
    @property
    def gdir(self) -> Path:
        return Path(self.game_dir.get().strip('" '))

    @property
    def ini_path(self) -> Path:
        return self.gdir / "BepInEx" / "config" / "dave_toggles.ini"

    @property
    def plugin_path(self) -> Path:
        return self.gdir / "BepInEx" / "plugins" / "DaveToggles" / "DaveToggles.dll"

    # --- действия
    def pick_dir(self):
        d = filedialog.askdirectory(initialdir=self.game_dir.get() or "C:\\")
        if d:
            self.game_dir.set(os.path.normpath(d))

    def on_dir_changed(self):
        self.settings["game_dir"] = self.game_dir.get()
        save_settings(self.settings)
        for k, v in read_ini(self.ini_path).items():
            self.vars[k].set(v)

    def apply(self):
        if not (self.gdir / GAME_EXE).exists():
            messagebox.showerror("Ошибка", f"Не нашёл {GAME_EXE} в указанной папке.")
            return
        try:
            write_ini(self.ini_path, {k: v.get() for k, v in self.vars.items()})
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить настройки:\n{e}")
        self.refresh_status(once=True)

    def launch(self):
        try:
            os.startfile(f"steam://rungameid/{STEAM_APP_ID}")
        except Exception:
            exe = self.gdir / GAME_EXE
            subprocess.Popen([str(exe)], cwd=str(self.gdir))

    def install(self):
        if not PAYLOAD_DIR.exists():
            messagebox.showerror("Ошибка", f"Нет папки с файлами мода:\n{PAYLOAD_DIR}")
            return
        if not (self.gdir / GAME_EXE).exists():
            messagebox.showerror("Ошибка", f"Не нашёл {GAME_EXE} в указанной папке.")
            return
        if game_running():
            messagebox.showwarning("Игра запущена", "Закройте игру перед установкой.")
            return
        try:
            for src in PAYLOAD_DIR.rglob("*"):
                if src.is_file():
                    dst = self.gdir / src.relative_to(PAYLOAD_DIR)
                    # не затираем настройки пользователя
                    if dst.exists() and dst.suffix in (".ini", ".cfg") and "config" in dst.parts:
                        continue
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
            disabled = self.gdir / "winhttp.dll.disabled"
            if disabled.exists():
                disabled.unlink()
            messagebox.showinfo("Готово", "Мод установлен. Запустите игру.")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось установить:\n{e}")
        self.refresh_status(once=True)

    def toggle_loader(self):
        """Полностью выключить/включить BepInEx (переименованием winhttp.dll)."""
        if game_running():
            messagebox.showwarning("Игра запущена", "Сначала закройте игру.")
            return
        on, off = self.gdir / "winhttp.dll", self.gdir / "winhttp.dll.disabled"
        try:
            if on.exists():
                on.rename(off)
            elif off.exists():
                off.rename(on)
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
        self.refresh_status(once=True)

    # --- статус
    def refresh_status(self, once: bool = False):
        g = self.gdir
        loader_on = (g / "winhttp.dll").exists() and (g / "BepInEx" / "core" / "BepInEx.dll").exists()
        loader_off = (g / "winhttp.dll.disabled").exists()
        plugin = self.plugin_path.exists()
        running = game_running()

        loaded = None
        log = g / "BepInEx" / "LogOutput.log"
        if running and log.exists():
            try:
                loaded = "Dave Toggles" in log.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                pass

        lines = [
            f"BepInEx: {'✅ включён' if loader_on else ('⏸ выключен' if loader_off else '❌ не установлен')}",
            f"Плагин: {'✅ на месте' if plugin else '❌ не найден — нажмите «Установить»'}",
            f"Игра: {'🟢 запущена' if running else '⚪ не запущена'}"
            + ("" if loaded is None else ("  •  мод загружен ✅" if loaded else "  •  мод ещё не загрузился…")),
        ]
        self.status.config(text="\n".join(lines))
        self.btn_loader.config(text="Выключить BepInEx" if loader_on else "Включить BepInEx",
                               state="normal" if (loader_on or loader_off) else "disabled")
        if not once:
            self.after(3000, self.refresh_status)


if __name__ == "__main__":
    App().mainloop()
