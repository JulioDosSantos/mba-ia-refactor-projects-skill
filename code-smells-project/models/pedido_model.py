from typing import Optional

from models.database import get_db


class PedidoModel:
    def listar_todos(self) -> list[dict]:
        return self._fetch_pedidos_with_itens(where_sql=None, params=())

    def listar_por_usuario(self, usuario_id: int) -> list[dict]:
        return self._fetch_pedidos_with_itens(
            where_sql="WHERE p.usuario_id = ?", params=(usuario_id,)
        )

    def buscar_produto_por_id(self, produto_id: int) -> Optional[dict]:
        cur = get_db().execute("SELECT * FROM produtos WHERE id = ?", (produto_id,))
        row = cur.fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "nome": row["nome"],
            "preco": row["preco"],
            "estoque": row["estoque"],
        }

    def criar_com_itens(self, usuario_id: int, itens: list[dict], total: float) -> int:
        db = get_db()
        cur = db.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)",
            (usuario_id, total),
        )
        pedido_id = cur.lastrowid

        for item in itens:
            db.execute(
                "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                (pedido_id, item["produto_id"], item["quantidade"], item["preco_unitario"]),
            )
            db.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
                (item["quantidade"], item["produto_id"]),
            )

        db.commit()
        return pedido_id

    def atualizar_status(self, pedido_id: int, novo_status: str) -> None:
        db = get_db()
        db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))
        db.commit()

    def _fetch_pedidos_with_itens(self, where_sql: Optional[str], params: tuple) -> list[dict]:
        """Single JOIN query — substitui o N+1 query do código antigo."""
        sql = """
            SELECT
                p.id AS pedido_id, p.usuario_id, p.status, p.total, p.criado_em,
                ip.produto_id, ip.quantidade, ip.preco_unitario,
                pr.nome AS produto_nome
            FROM pedidos p
            LEFT JOIN itens_pedido ip ON ip.pedido_id = p.id
            LEFT JOIN produtos pr ON pr.id = ip.produto_id
        """
        if where_sql:
            sql += " " + where_sql
        sql += " ORDER BY p.id"

        cur = get_db().execute(sql, params)
        rows = cur.fetchall()

        pedidos: dict[int, dict] = {}
        for r in rows:
            pid = r["pedido_id"]
            if pid not in pedidos:
                pedidos[pid] = {
                    "id": pid,
                    "usuario_id": r["usuario_id"],
                    "status": r["status"],
                    "total": r["total"],
                    "criado_em": r["criado_em"],
                    "itens": [],
                }
            if r["produto_id"] is not None:
                pedidos[pid]["itens"].append(
                    {
                        "produto_id": r["produto_id"],
                        "produto_nome": r["produto_nome"] or "Desconhecido",
                        "quantidade": r["quantidade"],
                        "preco_unitario": r["preco_unitario"],
                    }
                )

        return list(pedidos.values())
