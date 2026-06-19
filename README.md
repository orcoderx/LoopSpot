# LoopSpot VM Manager

A portable, dark-themed graphical desktop app for starting and shutting down a VirtualBox VM with real-time console output.

Built with [Dear PyGui](https://github.com/hoffstadt/DearPyGui) — no system GUI dependencies, installs cleanly to a virtualenv.

## Features

- **One-click start/shutdown** of a VirtualBox VM (headless)
- **Real-time console log** — streams script output as it runs
- **VM state detection** — polls every 3s, updates status, IP, and button states
- **Safe shutdown** — gracefully shuts down VM via SSH, then powers off the host
- **Modal confirmation dialog** — prevents accidental shutdown
- **Enterprise-grade dark theme** — custom green/red button palettes, disabled states, resizable layout
- **Self-contained** — auto-creates virtualenv and installs `dearpygui` on first launch
- **Portable across computers** — copy the folder, run `install.sh`, done

## Requirements

| Dependency | Notes |
|---|---|
| **Python 3.7+** | Virtualenv support |
| **VirtualBox** | `VBoxManage` must be on PATH |
| **VM: `deb-tower`** | Linux guest with SSH on port 2222 |

## Quick Start

```bash
cd <project-dir>
./loopspot.sh
```

The launcher creates a `.venv/`, installs Dear PyGui, and starts the app.

### Desktop Launcher (one-time)

```bash
bash install.sh
```

Registers a system launcher visible in GNOME Activities → search "LoopSpot".

## Project Structure

```
LoopSpot/
├── main.py                 # GUI application (Dear PyGui, ~390 lines)
├── loopspot.sh             # Launcher — venv setup + app start
├── install.sh              # Desktop launcher registration
├── start-loopspot.sh       # VM boot script
├── shutdown-loopspot.sh    # VM + host shutdown script
├── requirements.txt        # Python dependency (dearpygui)
├── icon.png                # Application icon (32×32)
├── LoopSpot.desktop        # Portable desktop shortcut
├── README.md               # This file
├── LICENSE                 # MIT
└── .gitignore
```

## Architecture

### UI (Dear PyGui)

- **Left panel** (270px): VM name, status, IP, START/SHUTDOWN buttons
- **Right panel** (remaining): Console output log with Clear button
- **Bottom bar**: Safe-to-close status text
- **Resize handler** repositions all panels on window resize

### VM State Machine

| State | START button | SHUTDOWN button | Status text |
|---|---|---|---|
| `running` | Disabled (green-off) | Enabled (red) | "VM is running. Safe to close." |
| `poweroff` | Enabled (green) | Disabled (red-off) | "VM is powered off." |
| `saved`/`aborted` | Enabled (RESUME) | Enabled (red) | "VM is saved/aborted. Safe to close." |
| `unknown` | Disabled | Disabled | — |

### Polling & Threading

- A background thread polls `VBoxManage showvminfo` every 3 seconds
- UI only updates when the state **changes** — no redundant redraws
- Script execution runs in a separate thread to keep UI responsive
- Main loop runs at ~4 FPS (`time.sleep(0.25)`)

### Log System

- `append_log()` incrementally adds new lines to the console — **never full rebuild**
- Index-based (`LOG_IDX`) tracking prevents duplicate appends
- Clear button resets both the text list and the index

### Button Theming

Each button has a separate **disabled theme** (identical colors for all three button states) that replaces the active theme when disabled. This eliminates hover flickering on inactive buttons.

## Shutdown Flow

1. "Shut Down" button → modal confirmation dialog
2. Confirmed → `shutdown-loopspot.sh` runs:
   - SSH into VM → `shutdown -h now`
   - Polls every 5s for `VMState=poweroff` (up to 2 min)
   - If VM doesn't shut down gracefully, offers force poweroff
   - Then: `systemctl poweroff -i` on the host

## Customization

Edit `main.py` to change:

| Variable | Default | Purpose |
|---|---|---|
| `VM_NAME` | `"deb-tower"` | VirtualBox VM name |
| `LEFT_W` | `270` | Left panel width in pixels |
| `PAD` | `20` | Content padding in pixels |
| `C_GREEN` / `C_RED` | — | Theme colors (RGB tuples) |

Edit scripts to adjust SSH port, user, timeout, etc.

## License

[MIT](LICENSE)
