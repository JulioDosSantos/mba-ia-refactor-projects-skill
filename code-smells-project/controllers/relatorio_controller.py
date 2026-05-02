from config.constants import (
    LIMIAR_DESCONTO_OURO, PERCENT_DESCONTO_OURO,
    LIMIAR_DESCONTO_PRATA, PERCENT_DESCONTO_PRATA,
    LIMIAR_DESCONTO_BRONZE, PERCENT_DESCONTO_BRONZE,
)
from models.relatorio_model import RelatorioModel


def _calcular_desconto(faturamento: float) -> float:
    if faturamento > LIMIAR_DESCONTO_OURO:
        return faturamento * PERCENT_DESCONTO_OURO
    if faturamento > LIMIAR_DESCONTO_PRATA:
        return faturamento * PERCENT_DESCONTO_PRATA
    if faturamento > LIMIAR_DESCONTO_BRONZE:
        return faturamento * PERCENT_DESCONTO_BRONZE
    return 0.0


class RelatorioController:
    def __init__(self, relatorio_model: RelatorioModel):
        self._relatorio = relatorio_model

    def vendas(self) -> dict:
        resumo = self._relatorio.vendas_resumo()
        faturamento = resumo["faturamento"]
        desconto = _calcular_desconto(faturamento)
        ticket_medio = (
            round(faturamento / resumo["total_pedidos"], 2)
            if resumo["total_pedidos"] > 0
            else 0
        )
        return {
            "status": "ok",
            "data": {
                "total_pedidos": resumo["total_pedidos"],
                "faturamento_bruto": round(faturamento, 2),
                "desconto_aplicavel": round(desconto, 2),
                "faturamento_liquido": round(faturamento - desconto, 2),
                "pedidos_pendentes": resumo["pendentes"],
                "pedidos_aprovados": resumo["aprovados"],
                "pedidos_cancelados": resumo["cancelados"],
                "ticket_medio": ticket_medio,
            },
        }

    def health(self) -> dict:
        return {"status": "ok", "data": self._relatorio.health()}
