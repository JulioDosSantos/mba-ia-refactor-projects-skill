from flask import Blueprint, jsonify, request

from controllers.task_controller import TaskController


def build_task_blueprint(controller: TaskController) -> Blueprint:
    bp = Blueprint("tasks", __name__)

    @bp.get("/tasks")
    def list_all():
        return jsonify(controller.list_all()["data"]), 200

    @bp.get("/tasks/search")
    def search():
        result = controller.search(
            query=request.args.get("q", ""),
            status=request.args.get("status", ""),
            priority=request.args.get("priority", ""),
            user_id=request.args.get("user_id", ""),
        )
        if result["status"] == "invalid":
            return jsonify({"error": result["error"]}), 400
        return jsonify(result["data"]), 200

    @bp.get("/tasks/stats")
    def stats():
        return jsonify(controller.stats()["data"]), 200

    @bp.get("/tasks/<int:task_id>")
    def get_one(task_id):
        result = controller.get_by_id(task_id)
        if result["status"] == "not_found":
            return jsonify({"error": "Task não encontrada"}), 404
        return jsonify(result["data"]), 200

    @bp.post("/tasks")
    def create():
        result = controller.create(request.get_json(silent=True))
        if result["status"] == "invalid":
            return jsonify({"error": result["error"]}), 400
        if result["status"] == "not_found":
            return jsonify({"error": result["error"]}), 404
        return jsonify(result["data"]), 201

    @bp.put("/tasks/<int:task_id>")
    def update(task_id):
        result = controller.update(task_id, request.get_json(silent=True))
        if result["status"] == "not_found":
            return jsonify({"error": "Task não encontrada"}), 404
        if result["status"] == "invalid":
            return jsonify({"error": result["error"]}), 400
        return jsonify(result["data"]), 200

    @bp.delete("/tasks/<int:task_id>")
    def delete(task_id):
        result = controller.delete(task_id)
        if result["status"] == "not_found":
            return jsonify({"error": "Task não encontrada"}), 404
        return jsonify({"message": "Task deletada com sucesso"}), 200

    return bp
