import os
import re
import subprocess


class AircrackModule:
    """Builds validated wireless auditing commands and executes them with proper privilege handling."""

    BSSID_RE = re.compile(r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$")
    IFACE_RE = re.compile(r"^[A-Za-z0-9_.-]{1,32}$")

    @classmethod
    def get_default_wordlist(cls) -> str:
        """Return path to bundled wordlist.txt if available."""
        # core/modules/aircrack.py -> parent(modules) -> parent(core) -> parent(root) -> wordlist.txt
        root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        default_wl = os.path.join(root_dir, "wordlist.txt")
        if os.path.isfile(default_wl):
            return default_wl
        return "/usr/share/wordlists/rockyou.txt"

    @classmethod
    def validate_interface(cls, iface: str) -> str:
        cleaned = iface.strip()
        if not cleaned or cleaned.startswith("-") or not cls.IFACE_RE.fullmatch(cleaned):
            raise ValueError("Invalid wireless interface name (e.g. wlan0, wlan0mon).")
        return cleaned

    @classmethod
    def validate_bssid(cls, bssid: str) -> str:
        cleaned = bssid.strip()
        if not cleaned:
            return ""
        if not cls.BSSID_RE.fullmatch(cleaned):
            raise ValueError("Invalid BSSID MAC address (expected format AA:BB:CC:DD:EE:FF).")
        return cleaned

    @staticmethod
    def _maybe_pkexec(cmd: list[str]) -> list[str]:
        if hasattr(os, "geteuid") and os.geteuid() != 0:
            return ["pkexec", *cmd]
        return cmd

    def list_interfaces_command(self) -> list[str]:
        return ["iwconfig"]

    def scan_wifi_command(self) -> list[str]:
        return ["nmcli", "-f", "SSID,BSSID,CHAN,SIGNAL,SECURITY", "dev", "wifi", "list"]

    def start_monitor_command(self, iface: str) -> list[str]:
        valid_iface = self.validate_interface(iface)
        return self._maybe_pkexec(["airmon-ng", "start", valid_iface])

    def stop_monitor_command(self, iface: str) -> list[str]:
        valid_iface = self.validate_interface(iface)
        return self._maybe_pkexec(["airmon-ng", "stop", valid_iface])

    def crack_handshake_command(self, cap_file: str, wordlist: str = "", bssid: str = "") -> list[str]:
        cap_clean = cap_file.strip()
        if not cap_clean:
            raise ValueError("Please provide a capture file (.cap / .pcap).")
        if not os.path.isfile(cap_clean):
            raise ValueError(f"Capture file does not exist: {cap_clean}")

        wl_clean = wordlist.strip()
        if not wl_clean:
            wl_clean = self.get_default_wordlist()
        if not os.path.isfile(wl_clean):
            raise ValueError(f"Wordlist file does not exist: {wl_clean}")

        cmd = ["aircrack-ng", "-w", wl_clean]
        valid_bssid = self.validate_bssid(bssid)
        if valid_bssid:
            cmd.extend(["-b", valid_bssid])
        cmd.append(cap_clean)
        return cmd

    def run_crack_command(self, cap_file: str, wordlist: str = "", bssid: str = "", timeout: int = 300) -> dict:
        """Build and execute aircrack-ng handshake cracking command."""
        cmd = self.crack_handshake_command(cap_file, wordlist, bssid)
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            return {
                "cmd": cmd,
                "returncode": result.returncode,
                "stdout": result.stdout or "",
                "stderr": result.stderr or "",
            }
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(f"aircrack-ng command timed out after {timeout}s") from exc
        except FileNotFoundError as exc:
            raise RuntimeError("aircrack-ng not found on PATH") from exc
