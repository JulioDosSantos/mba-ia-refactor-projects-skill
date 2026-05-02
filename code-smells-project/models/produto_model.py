from typing import Optional
from models.database import get_db


def _row_to_dict(row) -> dict:
    return {
        "id": row["id"],
        "nome": row["nome"],
        "descricao": row["descricao"],
        "preco": row["preco"],
        "estoque": row["estoque"],
        "categoria": row["categoria"],
        "ativo": row["ativo"],
        "criado_em": row["criado_em"],
    }


class ProdutoModel:
    def listar_todos(self) -> list[dict]:
        cur = get_db().execute("SELECT * FROM produtos")
        return [_row_to_dict(r) for r in cur.fetchall()]

    def buscar_por_id(self, produto_id: int) -> Optional[dict]:
        cur = get_db().execute("SELECT * FROM produtos WHERE id = ?", (produto_id,))
        row = cur.fetchone()
        return _row_to_dict(row) if row else None

    def criar(self, nome: str, descricao: str, preco: float, estoque: int, categoria: str) -> int:
        db = get_db()
        cur = db.execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            (nome, descricao, preco, estoque, categoria),
        )
        db.commit()
        return cur.lastrowid

    def atualizar(self, produto_id: int, nome: str, descricao: str, preco: float, estoque: int, categoria: str) -> None:
        db = get_db()
        db.execute(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
            (nome, descricao, preco, estoque, categoria, produto_id),
        )
        db.commit()

    def deletar(self, produto_id: int) -> None:
        db = get_db()
        db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
        db.commit()

    def buscar(
        self,
        termo: str = "",
        categoria: Optional[str] = None,
        preco_min: Optional[float] = None,
        preco_max: Optional[float] = None,
    ) -> list[dict]:
        clauses = ["1=1"]
        params: list = []
        if termo:
            clauses.append("(nome LIKE ? OR descricao LIKE ?)")
            like = f"%{termo}%"
            params.extend([like, like])
        if categoria:
            clauses.append("categoria = ?")
            params.append(categoria)
        if preco_min is not None:
            clauses.append("preco >= ?")
            params.append(preco_min)
        if preco_max is not None:
            clauses.append("preco <= ?")
            params.append(preco_max)

        sql = f"SELECT * FROM produtos WHERE {' AND '.join(clauses)}"
        cur = get_db().execute(sql, tuple(params))
        return [_row_to_dict(r) for r in cur.fetchall()]
