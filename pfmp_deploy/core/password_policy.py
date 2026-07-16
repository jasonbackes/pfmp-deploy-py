"""SLES password policy / dictionary checks."""

from __future__ import annotations

import re


SLES_COMMON_PASSWORDS = {
    "password",
    "123456",
    "welcome",
    "admin",
    "root",
    "suse",
    "sles",
    "powerflex",
    "dell",
    "changeme",
    "password123",
}


def check_password(password: str, username: str = "", host: str = "") -> list[str]:
    """Return a list of policy violations for a SLES root password.

    PFMP recommends a strong password with no dictionary words.
    """
    errors: list[str] = []
    if len(password) < 8:
        errors.append("Password must be at least 8 characters")
    if len(password) > 72:
        errors.append("Password must be 72 characters or less")
    if not re.search(r"[A-Z]", password):
        errors.append("Password must contain an uppercase letter")
    if not re.search(r"[a-z]", password):
        errors.append("Password must contain a lowercase letter")
    if not re.search(r"[0-9]", password):
        errors.append("Password must contain a digit")
    if not re.search(r"[^A-Za-z0-9]", password):
        errors.append("Password must contain a special character")
    if username and username.lower() in password.lower():
        errors.append("Password must not contain the username")
    if host and host.split(".")[0].lower() in password.lower():
        errors.append("Password must not contain the hostname")
    lower = password.lower()
    for word in SLES_COMMON_PASSWORDS:
        if word in lower:
            errors.append(f"Password must not contain dictionary word: {word}")
            break
    return errors
