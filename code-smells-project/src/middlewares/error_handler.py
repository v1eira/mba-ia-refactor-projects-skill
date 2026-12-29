"""Error handling centralizado: um único lugar traduz exceções em HTTP,
sem vazar mensagem interna ou stack para o cliente."""

import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from ..errors import ApiError

logger = logging.getLogger(__name__)


def registrar_error_handlers(app) -> None:
    @app.errorhandler(ApiError)
    def handle_api_error(error: ApiError):
        return jsonify({"erro": error.message, "sucesso": False}), error.status

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException):
        return jsonify({"erro": error.name, "sucesso": False}), error.code

    @app.errorhandler(Exception)
    def handle_unexpected(error: Exception):
        logger.exception("Erro inesperado")
        return jsonify({"erro": "Erro interno", "sucesso": False}), 500
