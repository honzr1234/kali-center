# Progress Report

## Goal
Create a native `.deb` application for Kali Linux that unifies common penetration testing and diagnostic tools into a clean, Material 3-inspired GUI.

## What's Done
- [x] Safe subprocess execution (`shell=False`) in `core/runner.py` and cancelable `CommandWorker` in `main.py`.
- [x] Removed duplicate `fixed_kali-center/` folder.
- [x] Added full module suite: `nmap.py`, `aircrack.py`, `webscan.py`, `netinfo.py`, `crypto.py`.
- [x] Built Material 3 dark theme (`ui/styles.qss`) and sidebar navigation UI (`main.py`) with shared live console (Stop, Copy, Save Log, Clear).
- [x] Updated `build_deb.sh` to install `apt` dependencies automatically (with `--skip-deps` option) and build `kali-center_1.1.0_all.deb`.
- [x] Updated `README.md` with accurate build/install steps and tool list.

## Files Changed
- `main.py`: Full sidebar GUI, 5 tool pages, cancelable `CommandWorker`, console actions.
- `core/runner.py`: Safe `shell=False` command execution.
- `core/modules/nmap.py`: Validated profiles, targets, ports, `pkexec` for `-O`.
- `core/modules/aircrack.py`: Interface/BSSID validation, monitor mode, Wi-Fi scan, handshake crack.
- `core/modules/webscan.py`: WhatWeb, Nikto, Gobuster command builders with URL validation.
- `core/modules/netinfo.py`: Local hostname, DNS, interfaces, routes, listening ports.
- `core/modules/crypto.py`: Offline hashing and password entropy analyzer.
- `ui/__init__.py`, `ui/styles.qss`: Material 3-inspired dark theme.
- `build_deb.sh`: Dependency install + `.deb` packaging.
- `README.md`, `PROGRESS.md`: Documentation updates.

## Next Steps
- [ ] Run `./build_deb.sh` on Kali Linux (this host lacks `dpkg-deb` and `PySide6`) and install the `.deb` via `sudo apt install`.
- [ ] Test GUI rendering and live tool runs (Nmap, Aircrack-ng, WhatWeb/Nikto/Gobuster) on Kali.
- [ ] Initialize Git repo (author email `honzik9336@gmail.com`) and push to `github.com/honzr1234/kali-center` if not already done.
