# Kali Command Center

A unified, native desktop GUI for Kali Linux that brings common security and diagnostic tools into one Material 3-inspired dark interface.

## Included Tools
- **Network Scanner (`nmap`)**: Quick, Service Version, Intense, Ping Sweep, and OS Detection profiles with optional port filtering.
- **Wireless (`aircrack-ng`, `airmon-ng`, `nmcli`, `iwconfig`)**: Interface listing, Wi-Fi scanning, monitor mode toggling (via `pkexec`), and handshake cracking with file pickers.
- **Web Recon (`whatweb`, `nikto`, `gobuster`)**: URL fingerprinting, configuration checks, and directory enumeration.
- **Network Info**: Hostname, DNS servers, interfaces (`ip -br addr`), routing table (`ip route`), and listening ports (`ss -tuln`).
- **Hash & Password**: Offline MD5/SHA-1/SHA-256/SHA-512 hash generator and password entropy analyzer.
- **Live Console**: Shared real-time output console with `shell=False` execution, Stop/Cancel, Copy, Save Log, and Clear.

## Installation on Kali Linux

1. Clone the repository:
   ```bash
   git clone https://github.com/honzr1234/kali-center.git
   cd kali-center
   ```
2. Run the build script (automatically installs required `apt` dependencies and builds the `.deb`):
   ```bash
   chmod +x build_deb.sh
   ./build_deb.sh
   ```
   To skip automatic `apt-get install`:
   ```bash
   ./build_deb.sh --skip-deps
   ```
3. Install the generated `.deb`:
   ```bash
   sudo apt install ./build_package/kali-center_1.1.0_all.deb
   ```

## Usage
Launch **Kali Command Center** from your application menu or run:
```bash
kali-center
```

To run directly from source without building a `.deb`:
```bash
pip install -r requirements.txt
python3 main.py
```

## Maintainer
- GitHub: `honzr1234`
- Developer Contact: `tawerard@gmail.com`

## License
MIT License - see `LICENSE` for details.
