"""Passwords and keys (tokens).

The database never has a real password or a real key. It has only a "hash":
a long text made from the password or the key. It is easy to make a hash,
but very hard to go back from a hash to the password.
"""
import hashlib
import secrets

from pwdlib import PasswordHash

# pwdlib is a library made for passwords. We use it because security code is easy to get wrong.
password_hasher = PasswordHash.recommended()


def hash_password(password):
    """Makes a hash from a password. The same password gives a different hash every time."""
    return password_hasher.hash(password)


def is_correct_password(password, password_hash):
    """Returns True if this password made this hash."""
    return password_hasher.verify(password, password_hash)


def make_token():
    """Makes a new secret key: a long random text that nobody can guess."""
    return secrets.token_urlsafe(32)


def hash_token(token):
    """Makes a hash from a key. The same key always gives the same hash, so we can search for it.

    A simple, fast hash (SHA-256) is OK here, because the key is long and random.
    It is NOT OK for passwords, because people choose short passwords that are easy to guess.
    """
    return hashlib.sha256(token.encode()).hexdigest()
