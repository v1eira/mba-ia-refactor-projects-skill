'use strict';

/** Erro esperado da aplicação, traduzido para HTTP pelo error handler. */
class ApiError extends Error {
  constructor(message, status = 400) {
    super(message);
    this.status = status;
  }
}

module.exports = { ApiError };
