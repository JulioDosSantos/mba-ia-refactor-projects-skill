import logging
from typing import Optional

from config.constants import STATUS_PEDIDO_VALIDOS
from models.pedido_model import PedidoModel

logger = logging.getLogger(__name__)


class PedidoController:
    def __init__(self, pedido_model: PedidoModel):
        self._pedidos = pedido_model

    def listar_todos(self) -> dict:
        return {"status": "ok", "data": self._pedidos.listar_todos()}

    def listar_por_usuario(self, usuario_id: int) -> dict:
        return {"status": "ok", "data": self._pedidos.listar_por_usuario(usuario_id)}

    def criar(self, payload: Optional[dict]) -> dict:
        if not payload:
            return {"status": "invalid", "error": "Dados inválidos"}
        usuario_id = payload.get("usuario_id")
        itens = payload.get("itens") or []
        if not usuario_id:
            return {"status": "invalid", "error": "usuario_id é obrigatório"}
        if not itens:
            return {"status": "invalid", "error": "Pedido deve ter pelo menos 1 item"}

        itens_normalizados = []
        total = 0.0
        for raw in itens:
            if "produto_id" not in raw or "quantidade" not in raw:
                return {"status": "invalid", "error": "Cada item precisa de produto_id e quantidade"}
            try:
                produto_id = int(raw["produto_id"])
                quantidade = int(raw["quantidade"])
            except (TypeError, ValueError):
                return {"status": "invalid", "error": "produto_id e quantidade devem ser inteiros"}
            if quantidade <= 0:
                return {"status": "invalid", "error": "Quantidade deve ser maior que zero"}

            produto = self._pedidos.buscar_produto_por_id(produto_id)
            if not produto:
                return {"status": "invalid", "error": f"Produto {produto_id} não encontrado"}
            if produto["estoque"] < quantidade:
                return {"status": "invalid", "error": f"Estoque insuficiente para {produto['nome']}"}

            itens_normalizados.append(
                {"produto_id": produto_id, "quantidade": quantidade, "preco_unitario": produto["preco"]}
            )
            total += produto["preco"] * quantidade

        pedido_id = self._pedidos.criar_com_itens(usuario_id, itens_normalizados, total)
        logger.info("Pedido %s criado para usuário %s (total=%.2f)", pedido_id, usuario_id, total)
        return {"status": "created", "data": {"pedido_id": pedido_id, "total": total}}

    def atualizar_status(self, pedido_id: int, payload: Optional[dict]) -> dict:
        if not payload:
            return {"status": "invalid", "error": "Dados inválidos"}
        novo_status = (payload.get("status") or "").strip()
        if novo_status not in STATUS_PEDIDO_VALIDOS:
            return {"status": "invalid", "error": "Status inválido"}
        self._pedidos.atualizar_status(pedido_id, novo_status)
        logger.info("Pedido %s -> %s", pedido_id, novo_status)
        return {"status": "ok"}
