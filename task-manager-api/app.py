"""Composition root da Task Manager API."""
import logging
from datetime import datetime, timezone

from flask import Flask, jsonify
from flask_cors import CORS

from config.settings import settings
from controllers.report_controller import CategoryController, ReportController
from controllers.task_controller import TaskController
from controllers.user_controller import UserController
from database import db
from middlewares.error_handler import register_error_handlers
from views.report_routes import build_report_blueprint
from views.task_routes import build_task_blueprint
from views.user_routes import build_user_blueprint


def create_app() -> Flask:
    logging.basicConfig(
        level=logging.DEBUG if settings.DEBUG else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = settings.DATABASE_URI
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SECRET_KEY"] = settings.SECRET_KEY
    app.config["DEBUG"] = settings.DEBUG

    CORS(app)
    db.init_app(app)

    # Necessary so SQLAlchemy knows about the models before create_all
    from models import task as _task  # noqa: F401
    from models import user as _user  # noqa: F401
    from models import category as _category  # noqa: F401

    with app.app_context():
        db.create_all()

    app.register_blueprint(build_task_blueprint(TaskController()))
    app.register_blueprint(build_user_blueprint(UserController()))
    app.register_blueprint(build_report_blueprint(ReportController(), CategoryController()))

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "timestamp": str(datetime.now(timezone.utc))}), 200

    @app.get("/")
    def index():
        return jsonify({"message": "Task Manager API", "version": "2.0"}), 200

    register_error_handlers(app)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host=settings.HOST, port=settings.PORT, debug=settings.DEBUG)
