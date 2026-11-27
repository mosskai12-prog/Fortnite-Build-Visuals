# Fortnite Build Visuals

A Windows 11 / Python 3.13 desktop project for researching and managing Fortnite build-visual presets.

## Safety first

This project is intentionally clean-room. The app does **not**:
- inject into Fortnite, read or write its process memory, or interact with anti-cheat;
- download or execute scripts;
- access Discord, browsers, passwords, cookies, or tokens;
- change Windows services, scheduled tasks, registry settings, or security settings;
- send telemetry or make network requests.

## Important limitation

There is not yet a verified method in this project for changing **only player-built structures**. NVIDIA LOD-bias / texture-filtering tweaks can affect other game textures too, so they must not be described as builds-only. Until a method is verified in-game and shown to be reversible, this app does not apply graphics tweaks to Fortnite.

## Current status

The current version is a local preset-workspace app. It lets you create, edit, duplicate, delete, and select profiles, with undo/redo, JSON backup export, and validated backup import/restore. Before restoring a backup, it creates a timestamped safety copy of the current workspace under `%LOCALAPPDATA%\\FortniteBuildVisuals\\backups\\`. It does not change Fortnite settings yet.

## Run

1. Install Python 3.13.
2. Open a terminal in this folder.
3. Run:

```powershell
py -3.13 -m pip install -r requirements.txt
py -3.13 src/main.py
```

All workspace data is stored locally in `%LOCALAPPDATA%\\FortniteBuildVisuals\\`.

## Project rules

Any future graphics feature must:
1. clearly state exactly which settings it changes;
2. create a backup before applying changes;
3. support restore and undo;
4. avoid game-process access, injection, anti-cheat interference, and unknown executables;
5. be tested to confirm whether it affects builds only or the whole game.
