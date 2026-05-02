from flask import Blueprint, jsonify, request

from controllers.pedido_controller import PedidoController


def build_pedido_blueprint(controller: PedidoController) -> Blueprint:
    bp = Blueprint("pedidos", __name__)

    @bp.post("/pedidos")
    def criar():
        result = controller.criar(request.get_json(silent=True))
        if result["status"] == "invalid":
            return jsonify({"erro": result["error"], "sucesso": False}), 400
        return jsonify({
            "dados": result["data"],
            "sucesso": True,
            "mensagem": "Pedido criado com sucesso",
        }), 201

    @bp.get("/pedidos")
    def listar():
        result = controller.listar_todos()
        return jsonify({"dados": result["data"], "sucesso": True}), 200

    @bp.get("/pedidos/usuario/<int:usuario_id>")
    def listar_por_usuario(usuario_id):
        result = controller.listar_por_usuario(usuario_id)
        return jsonify({"dados": result["data"], "sucesso": True}), 200

    @bp.put("/pedidos/<int:pedido_id>/status")
    def atualizar_status(pedido_id):
        result = controller.atualizar_status(pedido_id, request.get_json(silent=True))
        if result["status"] == "invalid":
            return jsonify({"erro": result["error"]}), 400
        return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200

    return bp
