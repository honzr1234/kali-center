import os
import re


class AircrackModule:
    """Builds validated wireless auditing commands using aircrack-ng and nmcli."""

    BSSID_RE = re.compile(r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$")
    IFACE_RE = re.compile(r"^[A-Za-z0-9_.-]{1,32}$")

    @classmethod
    def validate_interface(cls, iface: str) -> str:
        cleaned = iface.strip()
        if not cleaned or cleaned.startswith("-") or not cls.IFACE_RE.fullmatch(cleaned):
            raise ValueError("Invalid wireless interface name (e.g. wlan0, wlan0mon).")
        return cleaned

    @classmethod
    def validate_bssid(cls, bssid: str) -> str:
        cleaned = bssid.strip()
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

    def crack_handshake_command(self, cap_file: str, wordlist: str, bssid: str = "") -> list[str]:
        cap_clean = cap_file.strip()
        wl_clean = wordlist.strip()
        if not cap_clean or not os.path.isfile(cap_clean):
            raise ValueError("Capture file (.cap) does not exist.")
        if not wl_clean or not os.path.isfile(wl_clean):
            raise ValueError("Wordlist file does not exist.")

        cmd = ["aircrack-ng", "-w", wl_clean]
        if bssid.strip():
            cmd.extend(["-b", self.validate_bssid(bssid)])
        cmd.append(cap_clean)
        return cmd
