import hashlib
import os
from datetime import datetime, timezone

from database import db


HASH_ALGO = "pbkdf2_sha256"
HASH_ITERATIONS = 200_000
SALT_BYTES = 16


def _utcnow():
    return datetime.now(timezone.utc)


def _hash_password(plain: str) -> str:
    salt = os.urandom(SALT_BYTES)
    derived = hashlib.pbkdf2_hmac("sha256", plain.encode(), salt, HASH_ITERATIONS)
    return f"{HASH_ALGO}${HASH_ITERATIONS}${salt.hex()}${derived.hex()}"


def _verify_password(plain: str, stored: str) -> bool:
    if not stored:
        return False
    try:
        algo, iters, salt_hex, expected_hex = stored.split("$")
    except ValueError:
        return False
    if algo != HASH_ALGO:
        return False
    derived = hashlib.pbkdf2_hmac("sha256", plain.encode(), bytes.fromhex(salt_hex), int(iters))
    return derived.hex() == expected_hex


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default="user")
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=_utcnow)

    def to_dict(self) -> dict:
        """Public-safe: nunca inclui o hash da senha."""
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "active": self.active,
            "created_at": str(self.created_at) if self.created_at else None,
        }

    def set_password(self, plain: str) -> None:
        self.password = _hash_password(plain)

    def check_password(self, plain: str) -> bool:
        return _verify_password(plain, self.password)

    def is_admin(self) -> bool:
        return self.role == "admin"
