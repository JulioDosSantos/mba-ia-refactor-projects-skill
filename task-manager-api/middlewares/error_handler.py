import logging

from flask import jsonify

from database import db

logger = logging.getLogger(__name__)


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(_e):
        return jsonify({"error": "Recurso não encontrado"}), 404

    @app.errorhandler(405)
    def method_not_allowed(_e):
        return jsonify({"error": "Método HTTP não permitido"}), 405

    @app.errorhandler(Exception)
    def unhandled(e):
        logger.exception("Unhandled error: %s", e)
        try:
            db.session.rollback()
        except Exception:
            logger.warning("Failed to rollback session", exc_info=True)
        return jsonify({"error": "Erro interno do servidor"}), 500
