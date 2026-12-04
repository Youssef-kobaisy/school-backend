import base64
import hashlib
import hmac
import secrets

_ALGORITHM = "pbkdf2_sha256"
_ITERATIONS = 310_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _ITERATIONS)
    encode = lambda value: base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")
    return f"${_ALGORITHM}${_ITERATIONS}${encode(salt)}${encode(digest)}"


def verify_password(password: str, stored: str | None) -> tuple[bool, bool]:
    if not stored:
        return False, False

    if not stored.startswith(f"${_ALGORITHM}$"):
        return hmac.compare_digest(password, stored), True

    try:
        _, algorithm, iterations, salt_text, digest_text = stored.split("$")
        if algorithm != _ALGORITHM:
            return False, False
        iterations = int(iterations)
        if not 100_000 <= iterations <= 2_000_000:
            return False, False
        decode = lambda value: base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
        salt = decode(salt_text)
        expected = decode(digest_text)
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, iterations
        )
        return hmac.compare_digest(actual, expected), False
    except (ValueError, TypeError):
        return False, False
