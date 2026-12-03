"""Account rules shared by patient registration and provider setup."""
import re


def valid_email(email):
    return len(email) <= 254 and bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email))


def valid_password(password):
    return (
        8 <= len(password) <= 128
        and bool(re.search(r"[A-Z]", password))
        and bool(re.search(r"[0-9]", password))
        and any(not char.isalnum() and not char.isspace() for char in password)
    )
