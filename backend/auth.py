import hashlib
import hmac
import secrets
from backend.database import connect
from backend.config import DB_PATH


def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 300000).hex()
    return f"{salt}${digest}"


def verify_password(password, stored):
    salt, expected = stored.split("$")
    actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 300000).hex()
    return hmac.compare_digest(actual, expected)


def create_customer(customer_id, name, email, password, path=DB_PATH):
    create_account(customer_id, name, email, password, "customer", path)


def create_account(account_id, name, email, password, role, path=DB_PATH):
    """Local terminal setup only; customers cannot choose a support role in the UI."""
    if role not in ("customer", "support"):
        raise ValueError("Unknown account role.")
    import re
    email = email.lower().strip()
    if len(account_id.strip()) < 2 or len(name.strip()) < 2:
        raise ValueError("Account ID and name need at least two characters.")
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ValueError("Enter a valid email address.")
    if len(password) < 10:
        raise ValueError("Use at least 10 characters for the demo password.")
    with connect(path) as db:
        db.execute("INSERT INTO customers VALUES (?, ?, ?, ?, ?)",
                   (account_id.strip(), name.strip(), email, hash_password(password), role))


def authenticate(email, password, path=DB_PATH):
    with connect(path) as db:
        row = db.execute("SELECT * FROM customers WHERE email=?", (email.lower().strip(),)).fetchone()
    if row and verify_password(password, row["password_hash"]):
        return {key: row[key] for key in ("customer_id", "name", "email", "role")}
    return None


def register_customer(name, email, password, confirmation, path=DB_PATH):
    """Self-service registration can create only customer accounts."""
    import sqlite3
    from uuid import uuid4
    if password != confirmation:
        raise ValueError("The two passwords do not match.")
    account_id = "CUS-" + uuid4().hex[:16].upper()
    try:
        create_customer(account_id, name, email, password, path)
    except sqlite3.IntegrityError:
        raise ValueError("An account already uses this email. Sign in with that account.") from None
    return {"customer_id": account_id, "name": name.strip(), "email": email.strip().lower(), "role": "customer"}


def change_password(account_id, old_password, new_password, confirmation, path=DB_PATH):
    if len(new_password) < 10:
        raise ValueError("Use at least 10 characters for your new password.")
    if new_password != confirmation:
        raise ValueError("The new passwords do not match.")
    with connect(path) as db:
        row = db.execute("SELECT password_hash FROM customers WHERE customer_id=?", (account_id,)).fetchone()
        if not row or not verify_password(old_password, row["password_hash"]):
            raise ValueError("Your current password is incorrect.")
        db.execute("UPDATE customers SET password_hash=? WHERE customer_id=?", (hash_password(new_password), account_id))
