import os
import re


class WebScanModule:
    """Builds validated web reconnaissance commands (WhatWeb, Nikto, Gobuster)."""

    URL_RE = re.compile(r"^https?://[A-Za-z0-9._:/?=&%+-]+$")

    @classmethod
    def get_default_wordlist(cls) -> str:
        """Return path to bundled wordlist.txt or a common system wordlist."""
        root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        bundled = os.path.join(root_dir, "wordlist.txt")
        if os.path.isfile(bundled):
            return bundled

        fallbacks = [
            "/usr/share/wordlists/dirb/common.txt",
            "/usr/share/wordlists/dirbuster/directory-list-2.3-medium.txt",
        ]
        for f in fallbacks:
            if os.path.isfile(f):
                return f
        return "wordlist.txt"  # Hope it's in CWD

    @classmethod
    def validate_url(cls, url: str) -> str:
        cleaned = url.strip()
        if not cleaned or not cls.URL_RE.fullmatch(cleaned):
            raise ValueError("Enter a valid http:// or https:// URL.")
        return cleaned

    def whatweb_command(self, url: str) -> list[str]:
        return ["whatweb", self.validate_url(url)]

    def nikto_command(self, url: str) -> list[str]:
        return ["nikto", "-h", self.validate_url(url)]

    def gobuster_command(self, url: str, wordlist: str = "") -> list[str]:
        valid_url = self.validate_url(url)
        wl_clean = wordlist.strip()
        if not wl_clean:
            wl_clean = self.get_default_wordlist()

        if not os.path.isfile(wl_clean):
            raise ValueError(f"Wordlist not found: {wl_clean}")
        return ["gobuster", "dir", "-u", valid_url, "-w", wl_clean]
