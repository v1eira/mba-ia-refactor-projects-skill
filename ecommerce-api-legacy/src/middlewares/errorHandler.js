'use strict';

/**
 * Error handling centralizado + wrapper para handlers async.
 * Erros inesperados são logados no servidor e respondidos de forma
 * genérica, sem vazar detalhe interno para o cliente.
 */
const { ApiError } = require('../errors');

function asyncHandler(handler) {
  return (req, res, next) => Promise.resolve(handler(req, res, next)).catch(next);
}

// eslint-disable-next-line no-unused-vars
function errorHandler(err, req, res, next) {
  if (err instanceof ApiError) {
    return res.status(err.status).send(err.message);
  }
  console.error('Erro inesperado:', err);
  return res.status(500).send('Erro interno');
}

module.exports = { asyncHandler, errorHandler };
