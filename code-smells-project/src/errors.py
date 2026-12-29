"""Erros de domínio traduzidos para HTTP pelo error handler centralizado."""


class ApiError(Exception):
    """Erro esperado da aplicação, com status e mensagem seguros para o cliente."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status
