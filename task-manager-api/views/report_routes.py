from flask import Blueprint, jsonify, request

from controllers.report_controller import CategoryController, ReportController


def build_report_blueprint(report_controller: ReportController, category_controller: CategoryController) -> Blueprint:
    bp = Blueprint("reports", __name__)

    @bp.get("/reports/summary")
    def summary():
        return jsonify(report_controller.summary()["data"]), 200

    @bp.get("/reports/user/<int:user_id>")
    def per_user(user_id):
        result = report_controller.per_user(user_id)
        if result["status"] == "not_found":
            return jsonify({"error": "Usuário não encontrado"}), 404
        return jsonify(result["data"]), 200

    @bp.get("/categories")
    def list_categories():
        return jsonify(category_controller.list_all()["data"]), 200

    @bp.post("/categories")
    def create_category():
        result = category_controller.create(request.get_json(silent=True))
        if result["status"] == "invalid":
            return jsonify({"error": result["error"]}), 400
        return jsonify(result["data"]), 201

    @bp.put("/categories/<int:cat_id>")
    def update_category(cat_id):
        result = category_controller.update(cat_id, request.get_json(silent=True))
        if result["status"] == "not_found":
            return jsonify({"error": "Categoria não encontrada"}), 404
        if result["status"] == "invalid":
            return jsonify({"error": result["error"]}), 400
        return jsonify(result["data"]), 200

    @bp.delete("/categories/<int:cat_id>")
    def delete_category(cat_id):
        result = category_controller.delete(cat_id)
        if result["status"] == "not_found":
            return jsonify({"error": "Categoria não encontrada"}), 404
        return jsonify({"message": "Categoria deletada"}), 200

    return bp
