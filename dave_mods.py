"""
Dave the Diver: mod panel
Author: davesic

How it works:
  * BepInEx (mod loader) and the DaveToggles.dll plugin live in the game folder.
  * This window writes BepInEx/config/dave_toggles.ini; the plugin re-reads it
    every half a second, so every change kicks in live, mid-game.
  * Gold and teleports are sent as commands via BepInEx/config/dave_commands.txt.
  * Hotkeys F4-F11 work in-game; this window picks up those changes on its own.
  * UI languages: English, Russian, Ukrainian (switch in the header).

Run: python dave_mods.py   (standard library only, no pip needed)
"""

import json
import math
import os
import shutil
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

APP_DIR = Path(__file__).resolve().parent
PAYLOAD_DIR = APP_DIR / "payload"
SETTINGS_FILE = APP_DIR / "settings.json"
DEFAULT_GAME_DIR = r"D:\Steam\steamapps\common\Dave the Diver"
STEAM_APP_ID = "1868140"
GAME_EXE = "DaveTheDiver.exe"
VERSION = "1.5"

# --------------------------------------------------------------- translations
LANGS = [("en", "EN"), ("ru", "RU"), ("uk", "UA")]

TR = {
    "title":            {"en": "Dave the Diver: mods", "ru": "Dave the Diver: моды", "uk": "Dave the Diver: моди"},
    "subtitle":         {"en": "mod panel  ·  v{v}", "ru": "панель модов  ·  v{v}", "uk": "панель модів  ·  v{v}"},
    # cards
    "card_dive":        {"en": "Diving", "ru": "Погружение", "uk": "Занурення"},
    "card_nav":         {"en": "Navigation", "ru": "Навигация", "uk": "Навігація"},
    "card_gold":        {"en": "Gold", "ru": "Золото", "uk": "Золото"},
    "card_game":        {"en": "Game", "ru": "Игра", "uk": "Гра"},
    # toggles
    "infinite_oxygen":  {"en": "Infinite oxygen", "ru": "Безлимитный кислород", "uk": "Безлімітний кисень"},
    "no_weight":        {"en": "No weight limit", "ru": "Без веса", "uk": "Без ваги"},
    "infinite_ammo":    {"en": "Infinite ammo", "ru": "Бесконечные патроны", "uk": "Нескінченні набої"},
    "speed_enabled":    {"en": "Dave speed boost", "ru": "Ускорение Дэйва", "uk": "Прискорення Дейва"},
    "damage_enabled":   {"en": "Damage multiplier", "ru": "Множитель урона", "uk": "Множник шкоди"},
    # navigation
    "nav_quest":        {"en": "Quest target", "ru": "К цели квеста", "uk": "До цілі квесту"},
    "nav_photo":        {"en": "Photo spot", "ru": "К фото-точке", "uk": "До фото-точки"},
    "nav_back":         {"en": "Go back", "ru": "Назад", "uk": "Назад"},
    "nav_hint":         {"en": "Press again to hop to the next target. Works mid-dive, within the current area.",
                         "ru": "Повторное нажатие: к следующей цели. Работает в погружении, внутри текущей локации.",
                         "uk": "Повторне натискання: до наступної цілі. Працює під час занурення, у межах поточної локації."},
    "nav_need_game":    {"en": "Launch the game and start a dive first.",
                         "ru": "Сначала запустите игру и начните погружение.",
                         "uk": "Спершу запустіть гру й почніть занурення."},
    "nav_sent_quest":   {"en": "➜ Warping to the quest target: watch for the in-game popup.",
                         "ru": "➜ Телепорт к цели квеста: смотрите надпись в игре.",
                         "uk": "➜ Телепорт до цілі квесту: дивіться напис у грі."},
    "nav_sent_photo":   {"en": "➜ Warping to a photo spot: watch for the in-game popup.",
                         "ru": "➜ Телепорт к фото-точке: смотрите надпись в игре.",
                         "uk": "➜ Телепорт до фото-точки: дивіться напис у грі."},
    "nav_sent_back":    {"en": "➜ Warping back: watch for the in-game popup.",
                         "ru": "➜ Телепорт назад: смотрите надпись в игре.",
                         "uk": "➜ Телепорт назад: дивіться напис у грі."},
    # gold
    "gold_add":         {"en": "Add", "ru": "Добавить", "uk": "Додати"},
    "gold_hint":        {"en": "Works once a save is loaded.", "ru": "Работает, когда загружено сохранение.",
                         "uk": "Працює, коли завантажено збереження."},
    "gold_invalid":     {"en": "Enter an amount above zero.", "ru": "Введите сумму больше нуля.",
                         "uk": "Введіть суму більшу за нуль."},
    "gold_sending":     {"en": "⏳ Sending +{n}…", "ru": "⏳ Отправляю +{n}…", "uk": "⏳ Надсилаю +{n}…"},
    "gold_queued":      {"en": "⏳ +{n} queued: it'll land once you load a save.",
                         "ru": "⏳ +{n} в очереди: добавится, когда загрузите сохранение.",
                         "uk": "⏳ +{n} у черзі: додасться, коли завантажите збереження."},
    "gold_done":        {"en": "✓ Added +{n} gold", "ru": "✓ Добавлено +{n} золота", "uk": "✓ Додано +{n} золота"},
    # game card
    "play":             {"en": "▶  Play", "ru": "▶  Играть", "uk": "▶  Грати"},
    "install":          {"en": "Install mod", "ru": "Установить мод", "uk": "Встановити мод"},
    "loader_disable":   {"en": "Disable BepInEx", "ru": "Выкл. BepInEx", "uk": "Вимк. BepInEx"},
    "loader_enable":    {"en": "Enable BepInEx", "ru": "Вкл. BepInEx", "uk": "Увімк. BepInEx"},
    "change":           {"en": "change", "ru": "изменить", "uk": "змінити"},
    "chip_loader_on":   {"en": "● BepInEx", "ru": "● BepInEx", "uk": "● BepInEx"},
    "chip_loader_off":  {"en": "● BepInEx off", "ru": "● BepInEx выкл", "uk": "● BepInEx вимк"},
    "chip_loader_none": {"en": "● no BepInEx", "ru": "● нет BepInEx", "uk": "● немає BepInEx"},
    "chip_plugin_ok":   {"en": "● plugin", "ru": "● плагин", "uk": "● плагін"},
    "chip_plugin_none": {"en": "● no plugin", "ru": "● нет плагина", "uk": "● немає плагіна"},
    "chip_game_on":     {"en": "● game running", "ru": "● игра запущена", "uk": "● гру запущено"},
    "chip_game_off":    {"en": "● game not running", "ru": "● игра не запущена", "uk": "● гру не запущено"},
    # dialogs
    "err_title":        {"en": "Error", "ru": "Ошибка", "uk": "Помилка"},
    "err_no_exe":       {"en": "Couldn't find {exe} in the game folder.\nSet the folder at the bottom of the window.",
                         "ru": "Не нашёл {exe} в папке игры.\nУкажите папку внизу окна.",
                         "uk": "Не знайшов {exe} у теці гри.\nВкажіть теку внизу вікна."},
    "err_save":         {"en": "Couldn't save settings:\n{e}", "ru": "Не удалось сохранить настройки:\n{e}",
                         "uk": "Не вдалося зберегти налаштування:\n{e}"},
    "err_no_payload":   {"en": "The mod files folder is missing:\n{p}", "ru": "Нет папки с файлами мода:\n{p}",
                         "uk": "Немає теки з файлами мода:\n{p}"},
    "running_title":    {"en": "Game is running", "ru": "Игра запущена", "uk": "Гру запущено"},
    "close_to_install": {"en": "Close the game before installing.", "ru": "Закройте игру перед установкой.",
                         "uk": "Закрийте гру перед встановленням."},
    "close_first":      {"en": "Close the game first.", "ru": "Сначала закройте игру.", "uk": "Спершу закрийте гру."},
    "done_title":       {"en": "Done", "ru": "Готово", "uk": "Готово"},
    "installed":        {"en": "Mod installed. You're good to go!", "ru": "Мод установлен. Можно играть!",
                         "uk": "Мод встановлено. Можна грати!"},
    "install_fail":     {"en": "Install failed:\n{e}", "ru": "Не удалось установить:\n{e}",
                         "uk": "Не вдалося встановити:\n{e}"},
}

# --------------------------------------------------------------- look & feel
C = {
    "bg": "#081526",
    "card": "#0f2340",
    "card_hi": "#14305a",
    "line": "#1d3b66",
    "text": "#e8f3ff",
    "muted": "#7c98bd",
    "accent": "#29d3ff",
    "accent2": "#0aa6e0",
    "gold": "#ffc94d",
    "green": "#3ee08f",
    "red": "#ff6b7a",
    "off": "#2a4166",
    "knob": "#ffffff",
}
IS_WIN = sys.platform == "win32"
FONT = "Segoe UI" if IS_WIN else "DejaVu Sans"
F_TITLE = (FONT, 20, "bold")
F_H = (FONT, 12, "bold")
F_B = (FONT, 11)
F_S = (FONT, 9)
F_BTN = (FONT, 10, "bold")
F_BIG = (FONT, 14, "bold")

# key -> (icon, hotkey); labels come from TR
TOGGLES = [
    ("infinite_oxygen", "O₂", "F5"),
    ("no_weight", "kg", "F6"),
    ("infinite_ammo", "∞", "F7"),
    ("speed_enabled", "»", "F8"),
    ("damage_enabled", "×", "F4"),
]

# toggle -> (ini value key, min, max, step, default)
SLIDERS = {
    "speed_enabled": ("speed", 0.5, 5.0, 0.1, 1.5),
    "damage_enabled": ("damage", 1.0, 10.0, 0.5, 2.0),
}


def rounded_rect(cv, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return cv.create_polygon(pts, smooth=True, **kw)


# --------------------------------------------------------------- widgets

class Card(tk.Canvas):
    """Rounded card; put content into self.body."""

    def __init__(self, master, title, width, height, accent=C["accent"]):
        super().__init__(master, width=width, height=height, bg=C["bg"], highlightthickness=0)
        rounded_rect(self, 2, 2, width - 2, height - 2, 18, fill=C["card"], outline=C["line"])
        self.create_rectangle(22, 18, 26, 36, fill=accent, outline="")
        self.create_text(36, 27, text=title, anchor="w", fill=C["text"], font=F_H)
        self.body = tk.Frame(self, bg=C["card"])
        self.create_window(18, 48, window=self.body, anchor="nw", width=width - 36, height=height - 62)


class Toggle(tk.Canvas):
    W, H = 52, 28

    def __init__(self, master, command=None):
        super().__init__(master, width=self.W, height=self.H, bg=C["card"], highlightthickness=0, cursor="hand2")
        self.value = False
        self.command = command
        self._pos = 0.0
        self.bind("<Button-1>", lambda e: self.set(not self.value, notify=True))
        self._draw()

    def set(self, v, notify=False):
        v = bool(v)
        changed = v != self.value
        self.value = v
        self._animate()
        if notify and changed and self.command:
            self.command(v)

    def _animate(self):
        target = 1.0 if self.value else 0.0
        if abs(target - self._pos) <= 0.25:
            self._pos = target
            self._draw()
            return
        self._pos += 0.25 if target > self._pos else -0.25
        self._draw()
        self.after(12, self._animate)

    def _draw(self):
        self.delete("all")
        on = self._pos >= 0.5
        rounded_rect(self, 1, 1, self.W - 1, self.H - 1, 13, fill=C["accent2"] if on else C["off"], outline="")
        x = 4 + self._pos * (self.W - self.H)
        self.create_oval(x, 4, x + self.H - 8, self.H - 4, fill=C["knob"], outline="")


class Slider(tk.Canvas):
    def __init__(self, master, width, vmin, vmax, step, value, command=None):
        super().__init__(master, width=width, height=34, bg=C["card"], highlightthickness=0, cursor="hand2")
        self.w, self.vmin, self.vmax, self.step = width, vmin, vmax, step
        self.value = value
        self.command = command
        self.enabled = True
        self.pad = 12
        self.bind("<Button-1>", self._drag)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<ButtonRelease-1>", self._release)
        self._draw()

    def set(self, v):
        self.value = min(self.vmax, max(self.vmin, v))
        self._draw()

    def set_enabled(self, e):
        self.enabled = e
        self._draw()

    def _x(self, v):
        return self.pad + (v - self.vmin) / (self.vmax - self.vmin) * (self.w - 2 * self.pad)

    def _drag(self, e):
        frac = (e.x - self.pad) / (self.w - 2 * self.pad)
        v = self.vmin + max(0.0, min(1.0, frac)) * (self.vmax - self.vmin)
        self.set(round(v / self.step) * self.step)

    def _release(self, _e):
        if self.command:
            self.command(self.value)

    def _draw(self):
        self.delete("all")
        y = 17
        col = C["accent"] if self.enabled else C["muted"]
        rounded_rect(self, self.pad, y - 3, self.w - self.pad, y + 3, 3, fill=C["off"], outline="")
        x = self._x(self.value)
        rounded_rect(self, self.pad, y - 3, max(self.pad + 6, x), y + 3, 3, fill=col, outline="")
        for mark in range(math.ceil(self.vmin), math.floor(self.vmax) + 1):
            if mark > self.vmin:
                mx = self._x(mark)
                self.create_line(mx, y + 8, mx, y + 12, fill=C["line"])
        self.create_oval(x - 9, y - 9, x + 9, y + 9, fill=C["knob"], outline=col, width=3)


class Button(tk.Canvas):
    def __init__(self, master, text, command, width=120, height=36, bg=C["accent2"], fg="#ffffff",
                 hover=None, parent_bg=C["card"], font=F_BTN):
        super().__init__(master, width=width, height=height, bg=parent_bg, highlightthickness=0, cursor="hand2")
        self.w, self.h, self.text, self.command = width, height, text, command
        self.bg, self.fg, self.hover_bg, self.font = bg, fg, hover or bg, font
        self.bind("<Enter>", lambda e: self._draw(True))
        self.bind("<Leave>", lambda e: self._draw(False))
        self.bind("<Button-1>", lambda e: self.command())
        self._draw(False)

    def set_text(self, t):
        self.text = t
        self._draw(False)

    def _draw(self, hover):
        self.delete("all")
        rounded_rect(self, 1, 1, self.w - 1, self.h - 1, 12, fill=self.hover_bg if hover else self.bg, outline="")
        self.create_text(self.w / 2, self.h / 2, text=self.text, fill=self.fg, font=self.font)


# --------------------------------------------------------------- files / processes

def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def read_ini(path: Path) -> dict:
    d = {}
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith(("#", ";")):
                k, v = line.split("=", 1)
                d[k.strip().lower()] = v.strip()
    except FileNotFoundError:
        pass
    return d


def write_atomic(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def game_running() -> bool:
    if not IS_WIN:
        return False
    try:
        out = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {GAME_EXE}", "/NH"],
                             capture_output=True, text=True, creationflags=0x08000000).stdout
        return GAME_EXE.lower() in out.lower()
    except Exception:
        return False


def fmt_num(n: int) -> str:
    return f"{n:,}".replace(",", " ")


# --------------------------------------------------------------- app

class App(tk.Tk):
    WIDTH = 480

    def __init__(self):
        super().__init__()
        self.configure(bg=C["bg"])
        self.resizable(False, False)
        self.settings = load_json(SETTINGS_FILE)
        self.game_dir = self.settings.get("game_dir", DEFAULT_GAME_DIR)
        self.lang = self.settings.get("lang", "en")
        if self.lang not in dict(LANGS):
            self.lang = "en"
        self._ini_mtime = None
        self._pending_gold = 0
        self._running = False
        self._poll_job = None

        self._set_icon()
        self.build()
        self.after(10, self._style_titlebar)
        self.poll()

    # ---------- i18n
    def t(self, key, **kw):
        s = TR[key].get(self.lang) or TR[key]["en"]
        return s.format(**kw) if kw else s

    def set_lang(self, code):
        if code == self.lang:
            return
        self.lang = code
        self.settings["lang"] = code
        self._save_settings()
        self.build()
        if (self.gdir / GAME_EXE).exists():
            self.save_ini(quiet=True)  # in-game popups follow the panel language

    # ---------- build / rebuild the whole UI
    def build(self):
        gold_text = self.gold_var.get() if hasattr(self, "gold_var") else "10000"
        for w in self.winfo_children():
            w.destroy()
        self.title(self.t("title"))
        self.toggles, self.sliders, self.slider_labels = {}, {}, {}
        self.values = {k: v[4] for k, v in SLIDERS.items()}
        self._build_header()
        self._build_mods()
        self._build_nav()
        self._build_gold(gold_text)
        self._build_footer()
        self.load_from_ini()
        self._refresh_status()

    # ---------- paths
    @property
    def gdir(self) -> Path:
        return Path(self.game_dir.strip('" '))

    @property
    def ini_path(self) -> Path:
        return self.gdir / "BepInEx" / "config" / "dave_toggles.ini"

    @property
    def cmd_path(self) -> Path:
        return self.gdir / "BepInEx" / "config" / "dave_commands.txt"

    def _save_settings(self):
        try:
            SETTINGS_FILE.write_text(json.dumps(self.settings, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    # ---------- window chrome
    def _set_icon(self):
        """Custom icon instead of the Tk feather: a cyan bubble on a dark background."""
        size = 32
        img = tk.PhotoImage(width=size, height=size)
        bg, ring, fill, shine = C["bg"], C["accent"], "#0f5f8f", "#bff0ff"
        rows = []
        for y in range(size):
            row = []
            for x in range(size):
                r = ((x - 15.5) ** 2 + (y - 15.5) ** 2) ** 0.5
                if r <= 11.5 and ((x - 11) ** 2 + (y - 10) ** 2) <= 9:
                    row.append(shine)
                elif r <= 11.5:
                    row.append(fill)
                elif r <= 14:
                    row.append(ring)
                else:
                    row.append(bg)
            rows.append("{" + " ".join(row) + "}")
        img.put(" ".join(rows))
        self._icon = img
        self.iconphoto(True, img)

    def _style_titlebar(self):
        """Windows 10/11: dark title bar that matches the app (DWM API)."""
        if not IS_WIN:
            return
        try:
            import ctypes
            from ctypes import wintypes
            self.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id()) or self.winfo_id()
            dwm = ctypes.windll.dwmapi

            def set_attr(attr, value):
                v = ctypes.c_int(value)
                return dwm.DwmSetWindowAttribute(wintypes.HWND(hwnd), ctypes.c_uint(attr),
                                                 ctypes.byref(v), ctypes.sizeof(v))

            def colorref(hex_color):  # "#RRGGBB" -> 0x00BBGGRR
                r, g, b = int(hex_color[1:3], 16), int(hex_color[3:5], 16), int(hex_color[5:7], 16)
                return (b << 16) | (g << 8) | r

            if set_attr(20, 1) != 0:            # DWMWA_USE_IMMERSIVE_DARK_MODE (older builds use 19)
                set_attr(19, 1)
            set_attr(35, colorref("#0b4a7a"))   # DWMWA_CAPTION_COLOR (Windows 11)
            set_attr(36, colorref(C["text"]))   # DWMWA_TEXT_COLOR
            set_attr(34, colorref(C["line"]))   # DWMWA_BORDER_COLOR
            self.withdraw()                      # force a frame repaint
            self.deiconify()
        except Exception:
            pass

    # ---------- sections
    def _build_header(self):
        W, H = self.WIDTH, 96
        cv = tk.Canvas(self, width=W, height=H, bg=C["bg"], highlightthickness=0)
        cv.pack()
        top, bottom = (0x0b, 0x4a, 0x7a), (0x08, 0x15, 0x26)
        for i in range(H):
            k = i / H
            col = "#%02x%02x%02x" % tuple(int(a + (b - a) * k) for a, b in zip(top, bottom))
            cv.create_line(0, i, W, i, fill=col)
        for x, y, r in [(392, 70, 6), (412, 58, 3), (440, 76, 4), (458, 62, 2), (372, 82, 2)]:
            cv.create_oval(x - r, y - r, x + r, y + r, outline="#7fdcff", width=1.5)
        cv.create_text(24, 38, text="DAVE THE DIVER", anchor="w", fill=C["text"], font=F_TITLE)
        cv.create_text(26, 66, text=self.t("subtitle", v=VERSION), anchor="w", fill="#9cc6ea", font=F_S)

        # language switcher: EN | RU | UA
        x2, y1, y2, seg = W - 16, 16, 40, 42
        x1 = x2 - seg * len(LANGS)
        rounded_rect(cv, x1, y1, x2, y2, 11, fill="#0a2a48", outline="#1f5a8a")
        for i, (code, label) in enumerate(LANGS):
            sx = x1 + i * seg
            tag = f"lang_{code}"
            if code == self.lang:
                rounded_rect(cv, sx + 3, y1 + 3, sx + seg - 3, y2 - 3, 8, fill=C["accent2"], outline="", tags=tag)
            cv.create_text(sx + seg / 2, (y1 + y2) / 2, text=label, tags=tag,
                           fill="#ffffff" if code == self.lang else "#9cc6ea", font=(FONT, 9, "bold"))
            cv.create_rectangle(sx, y1, sx + seg, y2, outline="", fill="", tags=tag)
            cv.tag_bind(tag, "<Button-1>", lambda e, c=code: self.set_lang(c))
            cv.tag_bind(tag, "<Enter>", lambda e: cv.config(cursor="hand2"))
            cv.tag_bind(tag, "<Leave>", lambda e: cv.config(cursor=""))

    def _build_mods(self):
        card = Card(self, self.t("card_dive"), self.WIDTH - 24, 64 + len(TOGGLES) * 46 + len(SLIDERS) * 40)
        card.pack(padx=12, pady=(6, 6))
        b = card.body
        b.grid_columnconfigure(0, weight=1)
        for i, (key, icon, hk) in enumerate(TOGGLES):
            row = tk.Frame(b, bg=C["card"])
            row.grid(row=i * 2, column=0, sticky="ew", pady=4)
            ic = tk.Canvas(row, width=36, height=36, bg=C["card"], highlightthickness=0)
            ic.create_oval(2, 2, 34, 34, fill=C["card_hi"], outline=C["line"])
            ic.create_text(18, 18, text=icon, fill=C["accent"], font=(FONT, 11, "bold"))
            ic.pack(side="left")
            tk.Label(row, text=self.t(key), bg=C["card"], fg=C["text"], font=F_B).pack(side="left", padx=10)
            tg = Toggle(row, command=lambda v, k=key: self.on_toggle(k, v))
            tg.pack(side="right")
            tk.Label(row, text=hk, bg=C["card_hi"], fg=C["muted"], font=(FONT, 8, "bold"),
                     padx=6, pady=1).pack(side="right", padx=10)
            self.toggles[key] = tg
            if key in SLIDERS:
                _vkey, vmin, vmax, step, default = SLIDERS[key]
                srow = tk.Frame(b, bg=C["card"])
                srow.grid(row=i * 2 + 1, column=0, sticky="ew", pady=(0, 2))
                lbl = tk.Label(srow, text=f"x{default:.1f}", bg=C["card"], fg=C["accent"], font=F_H, width=5)
                lbl.pack(side="right")
                sl = Slider(srow, self.WIDTH - 24 - 36 - 70, vmin, vmax, step, default,
                            command=lambda v, k=key: self.on_slider_release(k))
                sl.pack(side="left", padx=(36, 0))
                sl.bind("<B1-Motion>", lambda e, k=key: (self.sliders[k]._drag(e), self._slider_preview(k)))
                sl.bind("<Button-1>", lambda e, k=key: (self.sliders[k]._drag(e), self._slider_preview(k)))
                self.sliders[key] = sl
                self.slider_labels[key] = lbl

    def _build_nav(self):
        card = Card(self, self.t("card_nav"), self.WIDTH - 24, 172, accent="#b48cff")
        card.pack(padx=12, pady=6)
        b = card.body
        row = tk.Frame(b, bg=C["card"])
        row.pack(fill="x")
        specs = [("nav_quest", "F9", "quest", "#7b5cff", "#9a82ff", 142),
                 ("nav_photo", "F10", "photo", "#2b8fd6", "#4fb0f0", 142),
                 ("nav_back", "F11", "back", C["card_hi"], C["line"], 112)]
        for key, hk, cmd, bg, hov, w in specs:
            col = tk.Frame(row, bg=C["card"])
            col.pack(side="left", padx=(0, 8))
            Button(col, self.t(key), lambda c=cmd: self.send_teleport(c), width=w, height=40,
                   bg=bg, hover=hov).pack()
            tk.Label(col, text=hk, bg=C["card"], fg=C["muted"], font=(FONT, 8, "bold")).pack(pady=(3, 0))
        self.nav_status = tk.Label(b, text=self.t("nav_hint"), bg=C["card"], fg=C["muted"], font=F_S,
                                   anchor="w", justify="left", wraplength=410)
        self.nav_status.pack(fill="x", pady=(8, 0))

    def _build_gold(self, gold_text):
        card = Card(self, self.t("card_gold"), self.WIDTH - 24, 178, accent=C["gold"])
        card.pack(padx=12, pady=6)
        b = card.body

        line = tk.Frame(b, bg=C["card"])
        line.pack(fill="x", pady=(2, 8))
        ebox = tk.Canvas(line, width=250, height=44, bg=C["card"], highlightthickness=0)
        rounded_rect(ebox, 1, 1, 249, 43, 12, fill=C["bg"], outline=C["line"])
        ebox.create_text(22, 22, text="+", fill=C["gold"], font=F_BIG)
        vcmd = (self.register(lambda s: s == "" or (s.isdigit() and len(s) <= 9)), "%P")
        self.gold_var = tk.StringVar(value=gold_text)
        self.gold_entry = tk.Entry(ebox, textvariable=self.gold_var, bg=C["bg"], fg=C["text"], bd=0,
                                   insertbackground=C["gold"], font=F_BIG, validate="key", validatecommand=vcmd,
                                   relief="flat", highlightthickness=0, width=13)
        ebox.create_window(38, 22, window=self.gold_entry, anchor="w")
        ebox.pack(side="left")
        self.gold_entry.bind("<Return>", lambda e: self.add_gold())
        Button(line, self.t("gold_add"), self.add_gold, width=170, height=44, bg=C["gold"], fg="#3a2600",
               hover="#ffd875", font=F_BIG).pack(side="right")

        chips = tk.Frame(b, bg=C["card"])
        chips.pack(fill="x")
        for amount in (1000, 10000, 100000, 1000000):
            Button(chips, "+" + fmt_num(amount), lambda a=amount: self.gold_var.set(str(a)),
                   width=98, height=28, bg=C["card_hi"], fg=C["gold"], hover=C["line"],
                   font=(FONT, 9, "bold")).pack(side="left", padx=(0, 6))

        self.gold_status = tk.Label(b, text=self.t("gold_hint"), bg=C["card"], fg=C["muted"], font=F_S, anchor="w")
        self.gold_status.pack(fill="x", pady=(10, 0))

    def _build_footer(self):
        card = Card(self, self.t("card_game"), self.WIDTH - 24, 166, accent=C["green"])
        card.pack(padx=12, pady=(6, 12))
        b = card.body

        chips = tk.Frame(b, bg=C["card"])
        chips.pack(fill="x")
        self.chip_loader = tk.Label(chips, bg=C["card_hi"], font=(FONT, 9, "bold"), padx=8, pady=3)
        self.chip_plugin = tk.Label(chips, bg=C["card_hi"], font=(FONT, 9, "bold"), padx=8, pady=3)
        self.chip_game = tk.Label(chips, bg=C["card_hi"], font=(FONT, 9, "bold"), padx=8, pady=3)
        for ch in (self.chip_loader, self.chip_plugin, self.chip_game):
            ch.pack(side="left", padx=(0, 6))

        btns = tk.Frame(b, bg=C["card"])
        btns.pack(fill="x", pady=12)
        Button(btns, self.t("play"), self.launch, width=116, height=38, bg=C["green"], fg="#04301b",
               hover="#6cf0ad").pack(side="left")
        Button(btns, self.t("install"), self.install, width=146, height=38, bg=C["card_hi"], fg=C["text"],
               hover=C["line"]).pack(side="left", padx=8)
        self.btn_loader = Button(btns, self.t("loader_disable"), self.toggle_loader, width=142, height=38,
                                 bg=C["card_hi"], fg=C["text"], hover=C["line"])
        self.btn_loader.pack(side="left")

        pathrow = tk.Frame(b, bg=C["card"])
        pathrow.pack(fill="x")
        self.path_label = tk.Label(pathrow, text=self._short_path(), bg=C["card"], fg=C["muted"], font=F_S,
                                   anchor="w")
        self.path_label.pack(side="left")
        link = tk.Label(pathrow, text=self.t("change"), bg=C["card"], fg=C["accent"], font=(FONT, 9, "underline"),
                        cursor="hand2")
        link.pack(side="right")
        link.bind("<Button-1>", lambda e: self.pick_dir())

    def _short_path(self):
        p = str(self.gdir)
        return "📁 " + (p if len(p) < 52 else "…" + p[-50:])

    # ---------- settings <-> ini
    def load_from_ini(self):
        d = read_ini(self.ini_path)
        for key, tg in self.toggles.items():
            tg.set(d.get(key, "0").lower() in ("1", "true", "on", "yes"))
        for key, (vkey, vmin, vmax, _step, default) in SLIDERS.items():
            try:
                v = max(vmin, min(vmax, float(d.get(vkey, str(default)).replace(",", "."))))
            except ValueError:
                v = default
            self.sliders[key].set(v)
            self._slider_preview(key)
        try:
            self._ini_mtime = self.ini_path.stat().st_mtime
        except OSError:
            self._ini_mtime = None

    def save_ini(self, quiet=False):
        if not (self.gdir / GAME_EXE).exists():
            if not quiet:
                messagebox.showerror(self.t("err_title"), self.t("err_no_exe", exe=GAME_EXE))
            return
        lines = [f"{k}={1 if tg.value else 0}" for k, tg in self.toggles.items()]
        for key, (vkey, *_rest) in SLIDERS.items():
            lines.append(f"{vkey}={self.values[key]:.2f}")
        lines.append(f"lang={self.lang}")
        try:
            write_atomic(self.ini_path, "\n".join(lines) + "\n")
            self._ini_mtime = self.ini_path.stat().st_mtime
        except Exception as e:
            if not quiet:
                messagebox.showerror(self.t("err_title"), self.t("err_save", e=e))

    def on_toggle(self, key, value):
        if key in self.sliders:
            self.sliders[key].set_enabled(value)
        self.save_ini()

    def _slider_preview(self, key):
        step = SLIDERS[key][3]
        v = round(round(self.sliders[key].value / step) * step, 2)
        self.values[key] = v
        self.slider_labels[key].config(text=f"x{v:.1f}")
        self.sliders[key].set_enabled(self.toggles[key].value)

    def on_slider_release(self, key):
        self._slider_preview(key)
        self.save_ini()

    # ---------- navigation (teleport)
    def send_teleport(self, what):
        if not (self.gdir / GAME_EXE).exists():
            messagebox.showerror(self.t("err_title"), self.t("err_no_exe", exe=GAME_EXE))
            return
        if not self._running:
            self.nav_status.config(text=self.t("nav_need_game"), fg=C["red"])
            return
        self.append_command(f"teleport={what}")
        self.nav_status.config(text=self.t(f"nav_sent_{what}"), fg="#b48cff")

    def append_command(self, line):
        lines = []
        try:
            lines = [l for l in self.cmd_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        except Exception:
            pass
        lines.append(line)
        write_atomic(self.cmd_path, "\n".join(lines) + "\n")

    # ---------- gold
    def add_gold(self):
        txt = self.gold_var.get().strip()
        if not txt.isdigit() or int(txt) <= 0:
            self.gold_status.config(text=self.t("gold_invalid"), fg=C["red"])
            return
        amount = min(int(txt), 999_999_999)
        if not (self.gdir / GAME_EXE).exists():
            messagebox.showerror(self.t("err_title"), self.t("err_no_exe", exe=GAME_EXE))
            return
        # if an earlier gold command hasn't run yet, stack the amounts
        total, others = amount, []
        try:
            for line in self.cmd_path.read_text(encoding="utf-8").splitlines():
                if line.startswith("add_gold="):
                    total += int(line.split("=", 1)[1])
                elif line.strip():
                    others.append(line.strip())
        except Exception:
            pass
        try:
            write_atomic(self.cmd_path, "\n".join(others + [f"add_gold={total}"]) + "\n")
        except Exception as e:
            messagebox.showerror(self.t("err_title"), str(e))
            return
        self._pending_gold = total
        key = "gold_sending" if self._running else "gold_queued"
        self.gold_status.config(text=self.t(key, n=fmt_num(total)), fg=C["gold"])

    def _gold_pending_in_file(self):
        try:
            return any(l.startswith("add_gold=") for l in self.cmd_path.read_text(encoding="utf-8").splitlines())
        except Exception:
            return False

    # ---------- actions
    def pick_dir(self):
        d = filedialog.askdirectory(initialdir=self.game_dir or "C:\\")
        if d:
            self.game_dir = os.path.normpath(d)
            self.settings["game_dir"] = self.game_dir
            self._save_settings()
            self.path_label.config(text=self._short_path())
            self.load_from_ini()

    def launch(self):
        try:
            os.startfile(f"steam://rungameid/{STEAM_APP_ID}")
        except Exception:
            subprocess.Popen([str(self.gdir / GAME_EXE)], cwd=str(self.gdir))

    def install(self):
        if not PAYLOAD_DIR.exists():
            messagebox.showerror(self.t("err_title"), self.t("err_no_payload", p=PAYLOAD_DIR))
            return
        if not (self.gdir / GAME_EXE).exists():
            messagebox.showerror(self.t("err_title"), self.t("err_no_exe", exe=GAME_EXE))
            return
        if game_running():
            messagebox.showwarning(self.t("running_title"), self.t("close_to_install"))
            return
        try:
            for src in PAYLOAD_DIR.rglob("*"):
                if src.is_file():
                    dst = self.gdir / src.relative_to(PAYLOAD_DIR)
                    if dst.exists() and "config" in dst.parts:
                        continue  # never overwrite the user's settings
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
            off = self.gdir / "winhttp.dll.disabled"
            if off.exists():
                off.unlink()
            self.save_ini(quiet=True)
            messagebox.showinfo(self.t("done_title"), self.t("installed"))
        except Exception as e:
            messagebox.showerror(self.t("err_title"), self.t("install_fail", e=e))

    def toggle_loader(self):
        """Turn BepInEx fully off/on (by renaming winhttp.dll)."""
        if game_running():
            messagebox.showwarning(self.t("running_title"), self.t("close_first"))
            return
        on, off = self.gdir / "winhttp.dll", self.gdir / "winhttp.dll.disabled"
        try:
            if on.exists():
                on.rename(off)
            elif off.exists():
                off.rename(on)
        except Exception as e:
            messagebox.showerror(self.t("err_title"), str(e))
        self._refresh_status()

    # ---------- background refresh
    def _chip(self, label, text, ok):
        label.config(text=text, fg=C["green"] if ok is True else (C["red"] if ok is False else C["muted"]))

    def _refresh_status(self):
        g = self.gdir
        loader_on = (g / "winhttp.dll").exists() and (g / "BepInEx" / "core" / "BepInEx.dll").exists()
        loader_off = (g / "winhttp.dll.disabled").exists()
        plugin = (g / "BepInEx" / "plugins" / "DaveToggles" / "DaveToggles.dll").exists()

        if loader_on:
            self._chip(self.chip_loader, self.t("chip_loader_on"), True)
        elif loader_off:
            self._chip(self.chip_loader, self.t("chip_loader_off"), None)
        else:
            self._chip(self.chip_loader, self.t("chip_loader_none"), False)
        self._chip(self.chip_plugin, self.t("chip_plugin_ok" if plugin else "chip_plugin_none"), plugin)
        self._chip(self.chip_game, self.t("chip_game_on" if self._running else "chip_game_off"),
                   True if self._running else None)
        self.btn_loader.set_text(self.t("loader_disable" if loader_on else "loader_enable"))

    def poll(self):
        self._running = game_running()
        self._refresh_status()

        # changes made in-game (hotkeys F4-F8)
        try:
            m = self.ini_path.stat().st_mtime
            if self._ini_mtime is not None and m != self._ini_mtime:
                self.load_from_ini()
        except OSError:
            pass

        # gold command processed?
        if self._pending_gold and not self._gold_pending_in_file():
            self.gold_status.config(text=self.t("gold_done", n=fmt_num(self._pending_gold)), fg=C["green"])
            self._pending_gold = 0

        self._poll_job = self.after(1000, self.poll)


if __name__ == "__main__":
    App().mainloop()
