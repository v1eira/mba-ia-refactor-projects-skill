"""Entry point (composition root) da Task Manager API.

Só monta a aplicação: config → banco → blueprints → error handler.
"""

import logging

from flask import Flask
from flask_cors import CORS

from config.settings import settings
from database import db
from middlewares.error_handler import registrar_error_handlers
from utils.helpers import utcnow
from views.report_routes import report_bp
from views.task_routes import task_bp
from views.user_routes import user_bp


def create_app() -> Flask:
    logging.basicConfig(level=logging.INFO)
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = settings.database_uri
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SECRET_KEY"] = settings.secret_key

    CORS(app, origins=settings.cors_origins)
    db.init_app(app)

    # Importa os models para o SQLAlchemy conhecer as tabelas no create_all.
    import models.category  # noqa: F401
    import models.task  # noqa: F401
    import models.user  # noqa: F401

    app.register_blueprint(task_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(report_bp)
    registrar_error_handlers(app)

    @app.route("/health")
    def health():
        return {"status": "ok", "timestamp": str(utcnow())}

    @app.route("/")
    def index():
        return {"message": "Task Manager API", "version": "1.0"}

    with app.app_context():
        db.create_all()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=settings.debug, host=settings.host, port=settings.port)
