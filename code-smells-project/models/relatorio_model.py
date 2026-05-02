from models.database import get_db


class RelatorioModel:
    def vendas_resumo(self) -> dict:
        db = get_db()
        cur = db.execute(
            """
            SELECT
                COUNT(*)                                              AS total_pedidos,
                COALESCE(SUM(total), 0)                               AS faturamento,
                SUM(CASE WHEN status = 'pendente'  THEN 1 ELSE 0 END) AS pendentes,
                SUM(CASE WHEN status = 'aprovado'  THEN 1 ELSE 0 END) AS aprovados,
                SUM(CASE WHEN status = 'cancelado' THEN 1 ELSE 0 END) AS cancelados
            FROM pedidos
            """
        )
        row = cur.fetchone()
        return {
            "total_pedidos": row["total_pedidos"],
            "faturamento": float(row["faturamento"]),
            "pendentes": int(row["pendentes"] or 0),
            "aprovados": int(row["aprovados"] or 0),
            "cancelados": int(row["cancelados"] or 0),
        }

    def health(self) -> dict:
        db = get_db()
        produtos = db.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
        usuarios = db.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
        pedidos = db.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]
        return {
            "database": "connected",
            "counts": {"produtos": produtos, "usuarios": usuarios, "pedidos": pedidos},
        }
