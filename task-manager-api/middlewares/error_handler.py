"""Error handling centralizado, sem vazar detalhe interno para o cliente."""

import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from errors import ApiError

logger = logging.getLogger(__name__)


def registrar_error_handlers(app) -> None:
    @app.errorhandler(ApiError)
    def handle_api_error(error: ApiError):
        return jsonify({"error": error.message}), error.status

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException):
        return jsonify({"error": error.name}), error.code

    @app.errorhandler(Exception)
    def handle_unexpected(error: Exception):
        logger.exception("Erro inesperado")
        return jsonify({"error": "Erro interno"}), 500
