import logging

from flask import jsonify

logger = logging.getLogger(__name__)


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"erro": "Recurso não encontrado"}), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        return jsonify({"erro": "Método HTTP não permitido"}), 405

    @app.errorhandler(Exception)
    def unhandled(e):
        logger.exception("Unhandled error: %s", e)
        return jsonify({"erro": "Erro interno do servidor"}), 500
