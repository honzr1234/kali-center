import os
import re


class WebScanModule:
    """Builds validated web reconnaissance commands (WhatWeb, Nikto, Gobuster)."""

    URL_RE = re.compile(r"^https?://[A-Za-z0-9._:/?=&%+-]+$")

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

    def gobuster_command(self, url: str, wordlist: str) -> list[str]:
        valid_url = self.validate_url(url)
        wl_clean = wordlist.strip() or "/usr/share/wordlists/dirb/common.txt"
        if not os.path.isfile(wl_clean):
            raise ValueError(f"Wordlist not found: {wl_clean}")
        return ["gobuster", "dir", "-u", valid_url, "-w", wl_clean]
