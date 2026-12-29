"""Passwords, login cookies, recovery codes and sealed AI keys."""

from __future__ import annotations

import hashlib
import json
import secrets
import threading

from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError
from nacl.exceptions import CryptoError
from nacl.public import PrivateKey, PublicKey, SealedBox

from .config import settings

_hasher = PasswordHasher()  # argon2id with 64 MB, as RFC 9106 advises
_room = threading.BoundedSemaphore(3)  # each hash needs 64 MB, so many logins at once must wait
_nobody = _hasher.hash(secrets.token_hex())
LETTERS = "ABCDEFGHJKMNPQRSTVWXYZ23456789"  # without those that look alike
COMMON = ("password", "qwertyuiop", "1234567890", "abcdefghij", "letmein", "iloveyou", "codetrace")


def hash_password(password: str) -> str:
    with _room:
        return _hasher.hash(password)


def check_password(saved: str | None, password: str) -> bool:
    """Takes as long for a name that doesn't exist, so the time reveals nothing."""
    with _room:
        try:
            return _hasher.verify(saved or _nobody, password) and saved is not None
        except (Argon2Error, InvalidHashError):
            return False


def weak(password: str, name: str) -> str:
    """Why this password is too easy to guess, or "" if it is fine."""
    small = password.lower()
    if len(password) < 12:
        return "Use at least 12 characters. Several words are easy to remember."
    if len(set(small)) < 5:
        return "This password repeats the same few characters."
    if name.lower() in small:
        return "Don't use your name in the password."
    left = small
    for word in COMMON:
        left = left.replace(word, "")
    return "This password is one of the first that an attacker tries." if len(left) < 5 else ""


def new_token() -> str:
    return secrets.token_urlsafe(32)


def new_recovery_code() -> str:
    """98 bits, in groups that can be written down."""
    code = "".join(secrets.choice(LETTERS) for _ in range(20))
    return "-".join(code[i : i + 5] for i in range(0, 20, 5))


def fingerprint(text: str) -> str:
    """For long random texts only. A password needs a slow function."""
    return hashlib.sha256(text.encode()).hexdigest()


def code_fingerprint(code: str) -> str:
    return fingerprint("".join(c for c in code.upper() if c.isalnum()))


def seal(user_id: str, key: str) -> bytes:
    """The user's number is inside, so a key can't be moved to another user."""
    box = SealedBox(PublicKey(bytes.fromhex(settings().seal_public)))
    return box.encrypt(json.dumps([user_id, key]).encode())


def unseal(user_id: str, sealed: bytes) -> str | None:
    try:
        owner, key = json.loads(SealedBox(PrivateKey(bytes.fromhex(settings().seal_private))).decrypt(sealed))
    except (CryptoError, ValueError):
        return None
    return key if owner == user_id else None


def new_seal() -> tuple[str, str]:
    private = PrivateKey.generate()
    return bytes(private).hex(), bytes(private.public_key).hex()
