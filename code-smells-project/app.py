"""Composition root da API da Loja."""
import logging

from flask import Flask
from flask_cors import CORS

from config.settings import settings
from controllers.pedido_controller import PedidoController
from controllers.produto_controller import ProdutoController
from controllers.relatorio_controller import RelatorioController
from controllers.usuario_controller import UsuarioController
from middlewares.error_handler import register_error_handlers
from models.database import init_schema, register_db_lifecycle
from models.pedido_model import PedidoModel
from models.produto_model import ProdutoModel
from models.relatorio_model import RelatorioModel
from models.usuario_model import UsuarioModel
from views.index_routes import index_bp
from views.pedido_routes import build_pedido_blueprint
from views.produto_routes import build_produto_blueprint
from views.relatorio_routes import build_relatorio_blueprint
from views.usuario_routes import build_usuario_blueprint


def create_app() -> Flask:
    logging.basicConfig(
        level=logging.DEBUG if settings.DEBUG else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    app = Flask(__name__)
    app.config["SECRET_KEY"] = settings.SECRET_KEY
    app.config["DEBUG"] = settings.DEBUG
    CORS(app)

    register_db_lifecycle(app)
    register_error_handlers(app)

    init_schema()

    produto_controller = ProdutoController(ProdutoModel())
    usuario_controller = UsuarioController(UsuarioModel())
    pedido_controller = PedidoController(PedidoModel())
    relatorio_controller = RelatorioController(RelatorioModel())

    app.register_blueprint(index_bp)
    app.register_blueprint(build_produto_blueprint(produto_controller))
    app.register_blueprint(build_usuario_blueprint(usuario_controller))
    app.register_blueprint(build_pedido_blueprint(pedido_controller))
    app.register_blueprint(build_relatorio_blueprint(relatorio_controller))

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host=settings.HOST, port=settings.PORT, debug=settings.DEBUG)
