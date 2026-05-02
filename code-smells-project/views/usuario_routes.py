from flask import Blueprint, jsonify, request

from controllers.usuario_controller import UsuarioController


def build_usuario_blueprint(controller: UsuarioController) -> Blueprint:
    bp = Blueprint("usuarios", __name__)

    @bp.get("/usuarios")
    def listar():
        result = controller.listar()
        return jsonify({"dados": result["data"], "sucesso": True}), 200

    @bp.get("/usuarios/<int:usuario_id>")
    def buscar(usuario_id):
        result = controller.buscar(usuario_id)
        if result["status"] == "not_found":
            return jsonify({"erro": "Usuário não encontrado"}), 404
        return jsonify({"dados": result["data"], "sucesso": True}), 200

    @bp.post("/usuarios")
    def criar():
        result = controller.criar(request.get_json(silent=True))
        if result["status"] == "invalid":
            return jsonify({"erro": result["error"]}), 400
        if result["status"] == "conflict":
            return jsonify({"erro": result["error"]}), 409
        return jsonify({"dados": result["data"], "sucesso": True}), 201

    @bp.post("/login")
    def login():
        result = controller.login(request.get_json(silent=True))
        if result["status"] == "invalid":
            return jsonify({"erro": result["error"]}), 400
        if result["status"] == "unauthorized":
            return jsonify({"erro": "Email ou senha inválidos", "sucesso": False}), 401
        return jsonify({"dados": result["data"], "sucesso": True, "mensagem": "Login OK"}), 200

    return bp
