from flask import Blueprint, jsonify, request

from controllers.user_controller import UserController


def build_user_blueprint(controller: UserController) -> Blueprint:
    bp = Blueprint("users", __name__)

    @bp.get("/users")
    def list_all():
        return jsonify(controller.list_all()["data"]), 200

    @bp.get("/users/<int:user_id>")
    def get_one(user_id):
        result = controller.get_by_id(user_id)
        if result["status"] == "not_found":
            return jsonify({"error": "Usuário não encontrado"}), 404
        return jsonify(result["data"]), 200

    @bp.post("/users")
    def create():
        result = controller.create(request.get_json(silent=True))
        if result["status"] == "invalid":
            return jsonify({"error": result["error"]}), 400
        if result["status"] == "conflict":
            return jsonify({"error": result["error"]}), 409
        return jsonify(result["data"]), 201

    @bp.put("/users/<int:user_id>")
    def update(user_id):
        result = controller.update(user_id, request.get_json(silent=True))
        if result["status"] == "not_found":
            return jsonify({"error": "Usuário não encontrado"}), 404
        if result["status"] == "invalid":
            return jsonify({"error": result["error"]}), 400
        if result["status"] == "conflict":
            return jsonify({"error": result["error"]}), 409
        return jsonify(result["data"]), 200

    @bp.delete("/users/<int:user_id>")
    def delete(user_id):
        result = controller.delete(user_id)
        if result["status"] == "not_found":
            return jsonify({"error": "Usuário não encontrado"}), 404
        return jsonify({"message": "Usuário deletado com sucesso"}), 200

    @bp.get("/users/<int:user_id>/tasks")
    def list_tasks(user_id):
        result = controller.list_tasks(user_id)
        if result["status"] == "not_found":
            return jsonify({"error": "Usuário não encontrado"}), 404
        return jsonify(result["data"]), 200

    @bp.post("/login")
    def login():
        result = controller.login(request.get_json(silent=True))
        if result["status"] == "invalid":
            return jsonify({"error": result["error"]}), 400
        if result["status"] == "unauthorized":
            return jsonify({"error": "Credenciais inválidas"}), 401
        if result["status"] == "forbidden":
            return jsonify({"error": result["error"]}), 403
        return jsonify(result["data"]), 200

    return bp
