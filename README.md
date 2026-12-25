# Kali Command Center

A unified GUI application for Kali Linux penetration testing tools. This application simplifies the workflow for tools like `nmap`, `aircrack-ng`, and others into a single, intuitive dashboard.

## Features
- **Nmap Module**: Quick port and service scanning.
- **Real-time Console**: See tool outputs directly in the GUI.
- **Material-inspired UI**: Clean, modern interface.
- **Modular Architecture**: Easily extendable with new tools.

## Installation

### Prerequisites
- Kali Linux (or any Debian-based distro)
- Python 3.x
- `nmap`, `aircrack-ng` installed.

### Building the .deb package
1. Clone the repository:
   ```bash
   git clone https://github.com/honzr1234/kali-center.git
   cd kali-center
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Build and install the `.deb` package:
   ```bash
   chmod +x build_deb.sh
   ./build_deb.sh
   sudo dpkg -i build_package/kali-center.deb
   ```

## Usage
Launch the application from your application menu or by running:
```bash
kali-center
```

## License
MIT License - See `LICENSE` for details.
