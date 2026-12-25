import hashlib
import math
import string


class CryptoModule:
    """Offline hashing and password strength analysis utilities."""

    ALGORITHMS = ("md5", "sha1", "sha256", "sha512")

    @classmethod
    def generate_hashes(cls, text: str) -> dict[str, str]:
        data = text.encode("utf-8")
        return {alg.upper(): hashlib.new(alg, data).hexdigest() for alg in cls.ALGORITHMS}

    @staticmethod
    def analyze_password(password: str) -> dict[str, object]:
        if not password:
            return {
                "length": 0,
                "entropy_bits": 0.0,
                "strength": "Empty",
                "details": "Enter a password to analyze.",
            }

        pool = 0
        classes: list[str] = []
        if any(c in string.ascii_lowercase for c in password):
            pool += 26
            classes.append("lowercase")
        if any(c in string.ascii_uppercase for c in password):
            pool += 26
            classes.append("uppercase")
        if any(c in string.digits for c in password):
            pool += 10
            classes.append("digits")
        if any(c in string.punctuation for c in password):
            pool += 32
            classes.append("symbols")
        if any(c.isspace() for c in password):
            pool += 1
            classes.append("spaces")
        if pool == 0:
            pool = 256

        entropy = round(len(password) * math.log2(pool), 1)
        if entropy < 28:
            strength = "Very Weak"
        elif entropy < 36:
            strength = "Weak"
        elif entropy < 60:
            strength = "Moderate"
        elif entropy < 80:
            strength = "Strong"
        else:
            strength = "Very Strong"

        return {
            "length": len(password),
            "entropy_bits": entropy,
            "strength": strength,
            "classes": ", ".join(classes) if classes else "other",
        }
