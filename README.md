<div align="center">

# 🤿 Dave the Diver Mod Panel

**A sleek little control panel for single-player *Dave the Diver*: infinite oxygen, no weight limit, infinite ammo, speed and damage multipliers, gold on demand, and one-key teleports to your quest objectives.**
Everything toggles live, mid-dive. No restarts, no menus, no fuss.

![Version](https://img.shields.io/badge/version-1.5-29d3ff)
![Game](https://img.shields.io/badge/Dave%20the%20Diver-Steam%20(Mono)-0aa6e0)
![BepInEx](https://img.shields.io/badge/BepInEx-5.4.23.4-6f42c1)
![Python](https://img.shields.io/badge/Python-3.8%2B-3776ab)
![Platform](https://img.shields.io/badge/Windows-10%20%2F%2011-0078d6)
![Languages](https://img.shields.io/badge/UI-EN%20%7C%20RU%20%7C%20UA-3ee08f)

Made by **davesic**

<img src="docs/screenshots/main-window.png" alt="Mod panel main window" width="420">

</div>

---

## 📑 Table of contents

- [Features](#features)
- [Screenshots](#screenshots)
- [Requirements](#requirements)
- [Installation](#installation)
- [Usage](#usage)
  - [Diving: oxygen, weight, ammo, speed, damage](#diving)
  - [Navigation: teleports](#navigation)
  - [Gold](#gold)
  - [Game: launch, install, status](#game)
  - [Language](#language)
- [Hotkeys](#hotkeys)
- [How it works](#how-it-works)
- [Repository layout](#repository-layout)
- [Config files](#config-files)
- [Building the plugin from source](#building)
- [Uninstalling](#uninstalling)
- [Troubleshooting / FAQ](#faq)
- [Keeping your saves safe](#saves)
- [Credits & licenses](#credits)

---

<a id="features"></a>
## ✨ Features

| | Mod | What it does | Hotkey |
|---|---|---|:---:|
| 🫧 | **Infinite oxygen** | Your O₂ never ticks down and refills to max after you take a hit | `F5` |
| 🎒 | **No weight limit** | Haul as much loot as you want, with no overweight slowdown or penalty | `F6` |
| 🔫 | **Infinite ammo** | Dave's gun never runs dry; the mag stays full | `F7` |
| ⚡ | **Speed boost** | Swim-speed multiplier from **x0.5** to **x5** (slider) | `F8` |
| ⚔️ | **Damage multiplier** | Dave's damage (harpoon, guns, melee and more) scaled from **x1** to **x10** (slider) | `F4` |
| 🧭 | **Warp to quest target** | Jumps you to whatever objective the game is currently pointing at; press again to cycle to the next one | `F9` |
| 📸 | **Warp to photo spot** | Cycles through the photo zones in your current area | `F10` |
| ↩️ | **Go back** | Takes you right back to where you were before the warp | `F11` |
| 💰 | **Gold** | Adds any amount of gold to your wallet | — |

On top of that:

- ✅ **Live toggles.** Flip a switch and it's active in-game within half a second.
- ✅ **In-game hotkeys** with on-screen popups; the panel syncs its switches automatically.
- ✅ **One-click install** of BepInEx and the plugin, straight from the panel.
- ✅ **Three UI languages**: English, Russian and Ukrainian. In-game popups follow your pick.
- ✅ **Fully themed dark UI**, Windows title bar included.
- ✅ **Zero dependencies**: plain Python, no `pip install` required.
- ✅ **Open-source plugin** (C#), easy to read and tweak.

---

<a id="screenshots"></a>
## 🖼 Screenshots

### Main window

<img src="docs/screenshots/main-window.png" alt="Main window" width="420">

### Three languages, one click

<img src="docs/screenshots/languages.png" alt="EN / RU / UA language switcher" width="900">

---

<a id="requirements"></a>
## 📋 Requirements

| What | Version / notes |
|---|---|
| **Windows** | 10 or 11 (the coloured title bar is Windows 11 only; on Windows 10 it's simply dark) |
| **Dave the Diver** | Steam version. The panel targets the **Mono** build of the game (your game folder has `MonoBleedingEdge` and `DaveTheDiver_Data\Managed`) |
| **Python** | 3.8 or newer, with Tkinter (included by default in the official python.org installer) |
| **BepInEx** | 5.4.23.4. Already bundled in `payload/`, nothing extra to download |

> ⚠️ **Don't run Wand, WeMod or other trainers at the same time.** They can clash with this plugin.

> ℹ️ **Not sure which build you have?** Open the game folder. If you see `GameAssembly.dll` and there's no `DaveTheDiver_Data\Managed` folder, you're on an IL2CPP build, and this plugin won't load there.

---

<a id="installation"></a>
## 🚀 Installation

### Option 1: through the panel (recommended)

1. **Grab the mod**: download the ZIP from the [Releases](../../releases) page (or `Code → Download ZIP`, or `git clone`) and extract it anywhere.
2. **Close the game** if it's running.
3. Launch the panel:
   ```bash
   python dave_mods.py
   ```
   (or just double-click `dave_mods.py`)
4. In the **Game** card at the bottom, check the game path. It defaults to
   `D:\Steam\steamapps\common\Dave the Diver`. If yours lives somewhere else, hit **change** and pick the folder that contains `DaveTheDiver.exe`.

   > 💡 Quick way to find it: in Steam, right-click the game → **Manage** → **Browse local files**.

5. Click **Install mod**. The panel copies BepInEx and the plugin into the game folder.
6. Click **▶ Play**. The first launch with BepInEx takes an extra 10–30 seconds. That's normal.

<img src="docs/screenshots/game.png" alt="Game card" width="420">

Once you're set, the **Game** card shows three green indicators: **BepInEx**, **plugin** and **game running**.

### Option 2: manual install

1. Copy **everything inside** `payload/` into the game folder (next to `DaveTheDiver.exe`), overwriting when asked.
   You should end up with:
   ```
   Dave the Diver/
   ├── winhttp.dll
   ├── doorstop_config.ini
   ├── .doorstop_version
   └── BepInEx/
       ├── core/            ← BepInEx files
       ├── config/          ← BepInEx.cfg, dave_toggles.ini
       └── plugins/
           └── DaveToggles/
               └── DaveToggles.dll
   ```
2. Launch the game through Steam.
3. Control everything with `dave_mods.py`, or go keyboard-only with the F4–F11 hotkeys.

---

<a id="usage"></a>
## 🎮 Usage

<a id="diving"></a>
### 🫧 Diving: oxygen, weight, ammo, speed, damage

<img src="docs/screenshots/mods.png" alt="Diving card" width="420">

- Flip a switch and the mod kicks in roughly half a second later.
- **Infinite oxygen.** Your O₂ stops draining with every breath and gets topped back up after hits. Remember that in *Dave the Diver* oxygen doubles as your health bar, so with this on you're practically unkillable.
- **No weight limit.** Removes the overweight slowdown and lets you keep picking stuff up past your cap. The in-game weight counter **still shows the real number** (in red). That's expected: there's no penalty.
- **Infinite ammo.** Only affects Dave's weapons; enemies still burn through ammo as usual. If you switch it on with an empty mag, reload once and you're set for good.
- **Speed boost.** Turn it on and set the multiplier with the slider (x0.5 to x5, 0.1 steps). The value applies when you let go of the slider. It automatically sits out scripted sequences so it won't break story scenes.
- **Damage multiplier.** Turn it on and pick a multiplier (x1 to x10, 0.5 steps). Only damage **dealt by Dave** is scaled: fish, enemies, bosses and breakables. Damage you take is unchanged. The multiplier is applied before the game's weak-spot bonus, so crits get boosted too.

<a id="navigation"></a>
### 🧭 Navigation: teleports

<img src="docs/screenshots/navigation.png" alt="Navigation card" width="420">

| Button | What it does |
|---|---|
| **Quest target** (`F9`) | Warps Dave to the nearest **active** quest objective. Press again to hop to the next one if the quest has several parts. Once you've visited them all, the cycle starts over |
| **Photo spot** (`F10`) | Same deal, cycling through the photo zones in the current area |
| **Go back** (`F11`) | Returns you to where you were before the last warp. Press it again to bounce back to the target |

**How targets are picked.** The plugin doesn't rely on a hardcoded list of coordinates. It asks the game itself which quest objectives are live right now: the same objects the waypoint marker, the signal radar, "swim here" triggers and investigation spots point to. That's why warps **adapt to any quest**, multi-step ones included.

You'll see a popup at the top of the screen, for example:

```
Quest target 1/3 · 45 m
```

If the destination is inside a rock, the plugin looks for a free spot nearby and kills your momentum so Dave doesn't drift off.

> ⚠️ **Teleport limitations**
> - Works **only while diving** and **only within the current area**. If the objective is in a different zone (say, the Sea People Village), you'll need to get there the normal way first.
> - If the game hasn't activated the objective yet (for example, you still need to talk to someone), you'll get "No quest targets in this area". That's expected.
> - Ended up somewhere weird? Hit **Go back** (`F11`).

<a id="gold"></a>
### 💰 Gold

<img src="docs/screenshots/gold.png" alt="Gold card" width="420">

1. Type an amount (digits only, up to 999 999 999) or tap a preset: **+1 000**, **+10 000**, **+100 000**, **+1 000 000**.
2. Hit **Add** or press `Enter`.
3. When the gold lands, you'll see `Gold: +N` in-game and `✓ Added +N gold` in the panel.

> ℹ️ Gold is added **once a save is loaded**. If you click **Add** on the main menu or with the game closed, the amount is queued and credited the next time you load a save. Multiple clicks stack.

<a id="game"></a>
### 🕹 Game: launch, install, status

| Element | Purpose |
|---|---|
| **● BepInEx** | Green: mod loader installed and enabled. Grey: disabled. Red: not installed |
| **● plugin** | Whether `DaveToggles.dll` is in the game folder |
| **● game running** | Whether `DaveTheDiver.exe` is running |
| **▶ Play** | Launches the game through Steam |
| **Install mod** | (Re)installs BepInEx and the plugin. Your settings in `BepInEx/config` are never overwritten |
| **Disable / Enable BepInEx** | Turns all mods fully off or on (renames `winhttp.dll`). Handy for a clean, unmodded run |
| **change** | Pick a different game folder. The path is remembered in `settings.json` |

<a id="language"></a>
### 🌐 Language

Use the **EN | RU | UA** switcher in the top-right corner of the panel. The whole UI switches instantly, and the in-game popups follow along. Your choice is saved, so the panel opens in the same language next time.

---

<a id="hotkeys"></a>
## ⌨️ Hotkeys

They work **right in the game**, no alt-tabbing needed.

| Key | Action |
|:---:|---|
| `F4` | Damage multiplier on/off (uses the slider value) |
| `F5` | Infinite oxygen on/off |
| `F6` | No weight limit on/off |
| `F7` | Infinite ammo on/off |
| `F8` | Speed boost on/off (uses the slider value) |
| `F9` | Warp to quest target (press again for the next one) |
| `F10` | Warp to photo spot |
| `F11` | Go back to where you were before the warp |

Each press shows a popup at the top of the screen for 2–3 seconds (e.g. `Infinite oxygen: ON`), and the panel's switches update on their own.

---

<a id="how-it-works"></a>
## 🔧 How it works

```mermaid
flowchart LR
    UI["🪟 dave_mods.py<br/>(Tkinter panel)"]
    INI["📄 BepInEx/config/<br/>dave_toggles.ini"]
    CMD["📄 BepInEx/config/<br/>dave_commands.txt"]
    PLG["🧩 DaveToggles.dll<br/>(BepInEx plugin)"]
    GAME["🤿 Dave the Diver"]
    UI -- "toggles, sliders, language" --> INI
    UI -- "gold, teleports" --> CMD
    INI -- "re-read every 0.5 s" --> PLG
    CMD -- "executed, then removed" --> PLG
    PLG -- "Harmony patches" --> GAME
    PLG -- "hotkeys F4–F8 → write back" --> INI
```

- **BepInEx 5** loads the plugin when the game starts (via `winhttp.dll` / Doorstop).
- **The `DaveToggles.dll` plugin** uses Harmony to hook a handful of game methods:

  | Mod | What gets patched |
  |---|---|
  | Oxygen | `PlayerBreathHandler.BreathUpdate`: skips the oxygen drain; `PlayerBreathHandler.Update`: tops O₂ back up |
  | Weight | `LootBox.CheckOverloadedState` (allow pickups) and `LootBox.RefreshOverweight` (drop the penalty) |
  | Ammo | `GunWeaponHandler.DecreaseBullet`: no ammo spent by the player's gun |
  | Speed | `PlayerCharacter.DetermineMoveSpeed`: multiplies the final swim speed |
  | Damage | `Damageable.TakeDamage`: scales `AttackData.damage` when Dave is the attacker |
  | Gold | calls the game's own `CommonDefine.AddPlayerGoods(gold, N)` |
  | Teleport | finds active `MissionTargetIndicator` / `MissionTargetRadar` / `MissionTargetDestination` / `MissionTargetInvestigate` and `PhotoZone` objects, then moves Dave via `PlayerCharacter.SetPosition` |

- **The `dave_mods.py` panel** just writes plain text files, so you can close and reopen it whenever you like without touching the game. The dark title bar uses the Windows DWM API, so the native minimise/close buttons and window snapping keep working.
- Most game classes are accessed via reflection. If a game update renames a method, only that one mod switches off and an error shows up in the log; the game itself keeps running.

---

<a id="repository-layout"></a>
## 📁 Repository layout

```
dave_mods/
├── dave_mods.py              ← the control panel (run this)
├── README.md
├── .gitignore
├── docs/
│   └── screenshots/          ← images for this README
├── payload/                  ← everything that gets copied into the game folder
│   ├── winhttp.dll           ← BepInEx / Doorstop
│   ├── doorstop_config.ini
│   ├── .doorstop_version
│   └── BepInEx/
│       ├── core/             ← BepInEx 5.4.23.4 + HarmonyX
│       ├── config/
│       │   ├── BepInEx.cfg       ← HideManagerGameObject = true
│       │   └── dave_toggles.ini  ← defaults (everything off)
│       └── plugins/DaveToggles/DaveToggles.dll
└── plugin_src/
    ├── DaveToggles.cs        ← plugin source
    └── DaveToggles.csproj    ← build project
```

---

<a id="config-files"></a>
## 📝 Config files

All of these live in `<game folder>\BepInEx\config\`.

### `dave_toggles.ini`: persistent settings

```ini
infinite_oxygen=1     ; infinite oxygen (1 = on, 0 = off)
no_weight=1           ; no weight limit
infinite_ammo=0       ; infinite ammo
speed_enabled=1       ; speed boost on
damage_enabled=1      ; damage multiplier on
speed=2.00            ; speed multiplier (0.5 … 5.0)
damage=3.00           ; damage multiplier (1.0 … 10.0)
lang=en               ; in-game popup language: en | ru | uk
```

You can edit this by hand even while the game is running; the plugin picks up the change within half a second.

### `dave_commands.txt`: one-shot commands

The panel creates this file; the plugin runs the commands and removes them.

```ini
add_gold=10000        ; add gold
teleport=quest        ; quest | photo | back
```

### `BepInEx\LogOutput.log`: the log

Everything the plugin does ends up here: startup, toggles, teleports (with the target object's name and coordinates) and errors. **Please attach this file when reporting a bug.**

---

<a id="building"></a>
## 🛠 Building the plugin from source

A prebuilt `DaveToggles.dll` already ships in `payload/`. You only need to rebuild if you change the code.

**You'll need:** the [.NET SDK](https://dotnet.microsoft.com/download) 6.0 or newer, plus **BepInEx installed in the game** (that's where `BepInEx.dll` and `0Harmony.dll` come from).

```bash
cd plugin_src
dotnet build -c Release -p:GamePath="D:\Steam\steamapps\common\Dave the Diver"
```

Output: `plugin_src\bin\Release\netstandard2.0\DaveToggles.dll`. Copy it to
`<game folder>\BepInEx\plugins\DaveToggles\` (and to `payload/BepInEx/plugins/DaveToggles/` so the **Install mod** button ships your new build).

> The project compiles directly against the game's own libraries in `DaveTheDiver_Data\Managed`; no NuGet packages required.

---

<a id="uninstalling"></a>
## 🗑 Uninstalling

**Temporarily:** click **Disable BepInEx** in the panel. Same button turns it back on.

**For good:** close the game and delete these from the game folder:

```
winhttp.dll
doorstop_config.ini
.doorstop_version
BepInEx\          (the whole folder)
```

Alternatively, in Steam: **Properties → Installed Files → Verify integrity of game files**. Steam restores the original files (BepInEx's own files may stick around; delete them by hand).

---

<a id="faq"></a>
## ❓ Troubleshooting / FAQ

<details>
<summary><b>"● plugin" or "● BepInEx" is red in the panel</b></summary>

Double-check the game path (bottom of the panel, **change**), close the game and hit **Install mod**.
</details>

<details>
<summary><b>The toggles don't do anything in-game</b></summary>

1. Make sure the game was **launched after installing** the mod. The plugin only loads on game start.
2. Open `BepInEx\LogOutput.log` and look for `Dave Toggles loaded`.
   - Not there? BepInEx didn't start. Check that `winhttp.dll` sits next to `DaveTheDiver.exe` and that your antivirus didn't quarantine it.
   - Seeing `Failed to apply Patch_...`? The game got updated and a method changed. Send over the log.
3. Don't run Wand/WeMod alongside it.
</details>

<details>
<summary><b>Hotkeys F4–F11 don't work</b></summary>

- The game window needs to be focused.
- On laptops, F-keys often need `Fn` held down.
- Check the log for errors.
</details>

<details>
<summary><b>Gold isn't being added</b></summary>

Gold is credited only when **a save is loaded**. On the main menu the command waits in the queue. Load your save and it'll come through automatically.
</details>

<details>
<summary><b>Teleport says "No quest targets in this area"</b></summary>

- The objective is in a different area: get there the normal way.
- The game hasn't activated it yet: finish the previous step first (dialogue, cutscene, etc.).
- Teleports only work while diving, not in the restaurant or on the boat.
</details>

<details>
<summary><b>Stuck after a teleport / camera acting up</b></summary>

Hit **Go back** (`F11`). If it keeps happening, send `LogOutput.log`; it records which object you were warped to.
</details>

<details>
<summary><b>The game updated and the mod stopped working</b></summary>

Steam updates usually leave BepInEx alone, but they can change the game's code. Hit **Install mod** first. If that doesn't help, the game's internals have changed and the plugin needs a fix: open an issue with the log.
</details>

<details>
<summary><b>The title bar is still white</b></summary>

Custom title bar colours are a Windows 11 feature. On Windows 10 the bar is just dark, and on very old Windows 10 builds it may stay default. Either way, the panel works fine.
</details>

<details>
<summary><b>The panel won't start: "No module named tkinter"</b></summary>

Reinstall Python from [python.org](https://www.python.org/downloads/) and make sure the **tcl/tk and IDLE** component is checked.
</details>

---

<a id="saves"></a>
## 💾 Keeping your saves safe

- The mods change the game's behaviour **in memory**. They don't touch game files or saves directly, except gold, which gets written to your save on the game's next autosave.
- Before experimenting (especially teleporting around story areas), **back up your saves**. They're usually located in
  `%USERPROFILE%\AppData\LocalLow\nexon\DAVE THE DIVER\`
- This mod is meant for **single-player only**.

---

<a id="credits"></a>
## 🙏 Credits & licenses

- [**BepInEx**](https://github.com/BepInEx/BepInEx): Unity plugin framework (LGPL-2.1). `payload/` contains the official, unmodified 5.4.23.4 build.
- [**HarmonyX**](https://github.com/BepInEx/HarmonyX): runtime method patching (MIT), bundled with BepInEx.
- *Dave the Diver* is owned by **MINTROCKET / NEXON**. This is an unofficial fan project and is not affiliated with or endorsed by them.

---

<div align="center">

Made with 🫧 by **davesic** · Happy diving!

</div>
