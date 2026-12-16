"""Password hashing and the session signing key.

Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes. The session
key is never hard-coded: it is read from the SECRET_KEY environment
variable, and a fresh random key is generated when it is not set.
"""

import hashlib
import hmac
import os
import secrets

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 200_000
SALT_BYTES = 16
MIN_PASSWORD_LENGTH = 6


def session_secret() -> str:
    """Return the signing key from the environment or a random one."""
    return os.environ.get("SECRET_KEY") or secrets.token_hex(32)


def hash_password(password: str) -> str:
    """Return algorithm, iterations, salt and digest in one string."""
    salt = secrets.token_bytes(SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, ITERATIONS
    )
    return f"{ALGORITHM}${ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Check a password against a stored hash in constant time."""
    try:
        algorithm, iterations, salt_hex, digest_hex = stored.split("$")
    except (ValueError, AttributeError):
        return False
    if algorithm != ALGORITHM:
        return False
    try:
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)
