from typing import Optional

from config.constants import CATEGORIAS_VALIDAS, NOME_PRODUTO_MIN, NOME_PRODUTO_MAX
from models.produto_model import ProdutoModel


class ProdutoController:
    def __init__(self, produto_model: ProdutoModel):
        self._produtos = produto_model

    def listar(self) -> dict:
        return {"status": "ok", "data": self._produtos.listar_todos()}

    def buscar(self, produto_id: int) -> dict:
        produto = self._produtos.buscar_por_id(produto_id)
        if not produto:
            return {"status": "not_found"}
        return {"status": "ok", "data": produto}

    def criar(self, payload: Optional[dict]) -> dict:
        ok, parsed_or_err = self._validar_payload(payload, requer_todos=True)
        if not ok:
            return {"status": "invalid", "error": parsed_or_err}
        novo_id = self._produtos.criar(**parsed_or_err)
        return {"status": "created", "data": {"id": novo_id}}

    def atualizar(self, produto_id: int, payload: Optional[dict]) -> dict:
        if not self._produtos.buscar_por_id(produto_id):
            return {"status": "not_found"}
        ok, parsed_or_err = self._validar_payload(payload, requer_todos=True)
        if not ok:
            return {"status": "invalid", "error": parsed_or_err}
        self._produtos.atualizar(produto_id, **parsed_or_err)
        return {"status": "ok"}

    def deletar(self, produto_id: int) -> dict:
        if not self._produtos.buscar_por_id(produto_id):
            return {"status": "not_found"}
        self._produtos.deletar(produto_id)
        return {"status": "ok"}

    def buscar_filtrado(self, termo: str, categoria: Optional[str], preco_min, preco_max) -> dict:
        try:
            preco_min_f = float(preco_min) if preco_min else None
            preco_max_f = float(preco_max) if preco_max else None
        except (TypeError, ValueError):
            return {"status": "invalid", "error": "preco_min/preco_max devem ser números"}
        resultados = self._produtos.buscar(termo, categoria, preco_min_f, preco_max_f)
        return {"status": "ok", "data": resultados, "total": len(resultados)}

    def _validar_payload(self, payload, *, requer_todos: bool):
        if not payload:
            return False, "Dados inválidos"
        for campo in ("nome", "preco", "estoque"):
            if requer_todos and campo not in payload:
                return False, f"{campo} é obrigatório"

        nome = payload.get("nome", "")
        descricao = payload.get("descricao", "")
        preco = payload.get("preco")
        estoque = payload.get("estoque")
        categoria = payload.get("categoria", "geral")

        try:
            preco = float(preco)
            estoque = int(estoque)
        except (TypeError, ValueError):
            return False, "preco/estoque devem ser numéricos"

        if preco < 0:
            return False, "Preço não pode ser negativo"
        if estoque < 0:
            return False, "Estoque não pode ser negativo"
        if len(nome) < NOME_PRODUTO_MIN:
            return False, "Nome muito curto"
        if len(nome) > NOME_PRODUTO_MAX:
            return False, "Nome muito longo"
        if categoria not in CATEGORIAS_VALIDAS:
            return False, f"Categoria inválida. Válidas: {list(CATEGORIAS_VALIDAS)}"

        return True, {
            "nome": nome,
            "descricao": descricao,
            "preco": preco,
            "estoque": estoque,
            "categoria": categoria,
        }
