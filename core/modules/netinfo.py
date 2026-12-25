import os
import socket
import subprocess


class NetInfoModule:
    """Collects local network, routing, DNS, and listening port information."""

    @staticmethod
    def _run_quick(cmd: list[str]) -> str:
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=5,
                shell=False,
            )
            out = (result.stdout or result.stderr).strip()
            return out if out else "(no output)"
        except FileNotFoundError:
            return f"(tool not installed: {cmd[0]})"
        except Exception as exc:
            return f"(error: {exc})"

    @staticmethod
    def get_dns_servers() -> list[str]:
        servers: list[str] = []
        resolv = "/etc/resolv.conf"
        if os.path.isfile(resolv):
            with open(resolv, "r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    stripped = line.strip()
                    if stripped.startswith("nameserver"):
                        parts = stripped.split()
                        if len(parts) >= 2:
                            servers.append(parts[1])
        return servers

    def get_summary(self) -> str:
        hostname = socket.gethostname()
        dns_list = self.get_dns_servers()
        interfaces = self._run_quick(["ip", "-br", "addr"])
        routes = self._run_quick(["ip", "route"])
        ports = self._run_quick(["ss", "-tuln"])

        sections = [
            f"=== Host ===\nHostname: {hostname}",
            "=== DNS Servers (/etc/resolv.conf) ===\n" + ("\n".join(dns_list) if dns_list else "(none found)"),
            f"=== Network Interfaces (ip -br addr) ===\n{interfaces}",
            f"=== Routing Table (ip route) ===\n{routes}",
            f"=== Listening Ports (ss -tuln) ===\n{ports}",
        ]
        return "\n\n".join(sections)
