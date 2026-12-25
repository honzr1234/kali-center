import os
import re


class NmapModule:
    """Builds validated Nmap commands for the GUI."""

    PROFILES = {
        "Quick Scan (-F -T4)": ["-F", "-T4"],
        "Service Version (-sV -T4)": ["-sV", "-T4"],
        "Intense Scan (-A -T4)": ["-A", "-T4"],
        "Ping Sweep (-sn)": ["-sn"],
        "OS Detection (-O, root)": ["-O", "-T4"],
    }

    @staticmethod
    def validate_target(target: str) -> list[str]:
        parts = target.strip().split()
        if not parts:
            raise ValueError("Please enter a target IP, hostname, or CIDR range.")
        for part in parts:
            if part.startswith("-") or not re.fullmatch(r"[A-Za-z0-9._:/,%-]+", part):
                raise ValueError(f"Invalid target token: {part}")
        return parts

    @staticmethod
    def validate_ports(ports: str) -> str:
        cleaned = ports.strip()
        if not cleaned:
            return ""
        if not re.fullmatch(r"[0-9,-]+", cleaned):
            raise ValueError("Ports must contain only digits, commas, and hyphens (e.g. 22,80,443 or 1-1000).")
        return cleaned

    def get_command(
        self,
        target: str,
        profile: str = "Service Version (-sV -T4)",
        ports: str = "",
        extra_args: list[str] | None = None,
    ) -> list[str]:
        targets = self.validate_target(target)
        args = list(self.PROFILES.get(profile, ["-sV", "-T4"]))

        clean_ports = self.validate_ports(ports)
        if clean_ports and "-sn" not in args:
            args.extend(["-p", clean_ports])

        if extra_args:
            args.extend(extra_args)

        cmd = ["nmap", *args, *targets]
        if "-O" in args and hasattr(os, "geteuid") and os.geteuid() != 0:
            cmd = ["pkexec", *cmd]
        return cmd
