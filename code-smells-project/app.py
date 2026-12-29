"""Entry point (composition root) da API da Loja.

Só monta a aplicação: config → banco → models → controllers → rotas.
Nenhuma regra de negócio ou rota é definida aqui.
"""

import logging

from flask import Flask
from flask_cors import CORS

from src.config.settings import settings
from src.controllers.pedido_controller import PedidoController
from src.controllers.produto_controller import ProdutoController
from src.controllers.sistema_controller import SistemaController
from src.controllers.usuario_controller import UsuarioController
from src.database import Database
from src.middlewares.error_handler import registrar_error_handlers
from src.models.pedido_model import PedidoModel
from src.models.produto_model import ProdutoModel
from src.models.usuario_model import UsuarioModel
from src.views.routes import criar_blueprint


def create_app(db: Database | None = None) -> Flask:
    logging.basicConfig(level=logging.INFO)
    app = Flask(__name__)
    app.config["SECRET_KEY"] = settings.secret_key
    app.config["DEBUG"] = settings.debug
    CORS(app, origins=settings.cors_origins)

    database = db or Database(settings.database_path)
    blueprint = criar_blueprint(
        produtos=ProdutoController(ProdutoModel(database)),
        usuarios=UsuarioController(UsuarioModel(database)),
        pedidos=PedidoController(PedidoModel(database)),
        sistema=SistemaController(database, settings),
    )
    app.register_blueprint(blueprint)
    registrar_error_handlers(app)
    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=settings.host, port=settings.port, debug=settings.debug)
