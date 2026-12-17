import hashlib
import secrets
import hmac


# ==============================
# PASSWORD HASHING
# ==============================

def hash_password(password, salt=None):

    if salt is None:
        salt = secrets.token_bytes(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        200000
    )

    return hashed.hex(), salt.hex()


# ==============================
# PASSWORD VERIFICATION
# ==============================

def verify_password(password, stored_hash, stored_salt):

    salt = bytes.fromhex(stored_salt)

    new_hash, _ = hash_password(password, salt)

    return hmac.compare_digest(new_hash, stored_hash)