import os
import re
import subprocess


class NmapModule:
    """Builds validated Nmap commands and executes them with proper privilege handling."""

    PROFILES = {
        "Quick Scan (-F -T4)": ["-F", "-T4"],
        "Service Version (-sV -T4)": ["-sV", "-T4"],
        "Intense Scan (-A -T4)": ["-A", "-T4"],
        "Ping Sweep (-sn)": ["-sn"],
        "OS Detection (-O, root)": ["-O", "-T4"],
    }

    @staticmethod
    def _maybe_pkexec(cmd: list[str]) -> list[str]:
        """Prepend pkexec if not running as root."""
        if hasattr(os, "geteuid") and os.geteuid() != 0:
            return ["pkexec", *cmd]
        return cmd

    @staticmethod
    def validate_target(target: str) -> list[str]:
        """Validate and parse the target string into individual tokens.

        Supports IP addresses, hostnames, and CIDR ranges (e.g. 192.168.1.0/24).
        Each token must not start with '-' and must match the allowed character set.
        """
        cleaned = target.strip()
        if not cleaned:
            raise ValueError("Please enter a target IP, hostname, or CIDR range.")
        parts = cleaned.split()
        validated: list[str] = []
        for part in parts:
            if part.startswith("-"):
                raise ValueError(f"Invalid target token (starts with '-'): {part}")
            # Accept bare IPv4/IPv6/hostnames or CIDR suffix (e.g. 192.168.1.0/24 or fe80::1)
            if not re.fullmatch(r"[A-Za-z0-9._:-]+(?:/[0-9]+)?", part):
                raise ValueError(f"Invalid target token: {part}")
            validated.append(part)
        if not validated:
            raise ValueError("Please enter a target IP, hostname, or CIDR range.")
        return validated

    @staticmethod
    def validate_ports(ports: str) -> str:
        """Validate and clean the port specification.

        Accepts only digits, commas, and hyphens (e.g. 22,80,443 or 1-1000).
        Returns empty string if no ports specified.
        """
        cleaned = ports.strip()
        if not cleaned:
            return ""
        if not re.fullmatch(r"[0-9,-]+", cleaned):
            raise ValueError(
                "Ports must contain only digits, commas, and hyphens "
                "(e.g. 22,80,443 or 1-1000)."
            )
        return cleaned

    @staticmethod
    def validate_profile(profile: str) -> list[str]:
        """Return the argument list for the given profile name.

        Raises ValueError if the profile is not recognized.
        """
        if profile not in NmapModule.PROFILES:
            available = ", ".join(NmapModule.PROFILES.keys())
            raise ValueError(
                f"Unknown profile '{profile}'. Available: {available}"
            )
        return list(NmapModule.PROFILES[profile])

    @classmethod
    def get_command(
        cls,
        target: str,
        profile: str = "Service Version (-sV -T4)",
        ports: str = "",
        extra_args: list[str] | None = None,
    ) -> list[str]:
        """Build a validated nmap command list.

        Returns a list of tokens ready for subprocess execution.
        The command is NOT executed here; call run_command() or subprocess.run() yourself.
        """
        targets = cls.validate_target(target)
        args = cls.validate_profile(profile)

        clean_ports = cls.validate_ports(ports)
        if clean_ports and "-sn" not in args:
            args.extend(["-p", clean_ports])

        if extra_args:
            args.extend(extra_args)

        cmd = ["nmap", *args, *targets]
        cmd = cls._maybe_pkexec(cmd)
        return cmd

    @classmethod
    def run_command(
        cls,
        target: str,
        profile: str = "Service Version (-sV -T4)",
        ports: str = "",
        extra_args: list[str] | None = None,
        timeout: int = 300,
    ) -> dict:
        """Build and execute the nmap command, returning results.

        Returns a dict with keys: 'cmd' (the command list), 'returncode', 'stdout', 'stderr'.
        Raises RuntimeError if the command is not found or times out.
        """
        cmd = cls.get_command(target, profile, ports, extra_args)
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
            raise RuntimeError(f"nmap command timed out after {timeout}s") from exc
        except FileNotFoundError as exc:
            raise RuntimeError(f"nmap not found on PATH") from exc
