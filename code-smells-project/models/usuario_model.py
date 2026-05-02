import hashlib
import os
from typing import Optional

from models.database import get_db


HASH_ALGO = "pbkdf2_sha256"
HASH_ITERATIONS = 200_000
SALT_BYTES = 16


def hash_password(plain: str) -> str:
    """Hash com PBKDF2-SHA256. Formato: pbkdf2_sha256$<iter>$<salt_hex>$<hash_hex>."""
    salt = os.urandom(SALT_BYTES)
    derived = hashlib.pbkdf2_hmac("sha256", plain.encode(), salt, HASH_ITERATIONS)
    return f"{HASH_ALGO}${HASH_ITERATIONS}${salt.hex()}${derived.hex()}"


def verify_password(plain: str, stored: str) -> bool:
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


def _row_to_public(row) -> dict:
    """Sempre exclui a senha — public-safe."""
    return {
        "id": row["id"],
        "nome": row["nome"],
        "email": row["email"],
        "tipo": row["tipo"],
        "criado_em": row["criado_em"],
    }


class UsuarioModel:
    def listar_todos(self) -> list[dict]:
        cur = get_db().execute("SELECT * FROM usuarios")
        return [_row_to_public(r) for r in cur.fetchall()]

    def buscar_por_id(self, usuario_id: int) -> Optional[dict]:
        cur = get_db().execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,))
        row = cur.fetchone()
        return _row_to_public(row) if row else None

    def buscar_por_email(self, email: str) -> Optional[dict]:
        """Inclui senha (hash) — para uso interno em login. Não retornar via API."""
        cur = get_db().execute("SELECT * FROM usuarios WHERE email = ?", (email,))
        row = cur.fetchone()
        if not row:
            return None
        return {**_row_to_public(row), "senha": row["senha"]}

    def criar(self, nome: str, email: str, senha_plain: str, tipo: str = "cliente") -> int:
        db = get_db()
        cur = db.execute(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            (nome, email, hash_password(senha_plain), tipo),
        )
        db.commit()
        return cur.lastrowid
