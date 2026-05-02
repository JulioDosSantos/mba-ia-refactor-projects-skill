from flask import Blueprint, jsonify

from controllers.relatorio_controller import RelatorioController


def build_relatorio_blueprint(controller: RelatorioController) -> Blueprint:
    bp = Blueprint("relatorios", __name__)

    @bp.get("/relatorios/vendas")
    def vendas():
        result = controller.vendas()
        return jsonify({"dados": result["data"], "sucesso": True}), 200

    @bp.get("/health")
    def health():
        result = controller.health()
        data = result["data"]
        return jsonify({
            "status": "ok",
            "database": data["database"],
            "counts": data["counts"],
            "versao": "2.0.0",
        }), 200

    return bp
