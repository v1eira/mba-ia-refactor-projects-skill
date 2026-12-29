'use strict';

/**
 * Entry point (composition root) da LMS API.
 * Só monta a aplicação: config → banco → rotas → error handler.
 */
const express = require('express');
const { config } = require('./config');
const { Database } = require('./database');
const { createRouter } = require('./views/routes');
const { errorHandler } = require('./middlewares/errorHandler');

async function createApp() {
  const db = new Database(config.databasePath);
  await db.init();

  const app = express();
  app.use(express.json());
  app.use(createRouter(db));
  app.use(errorHandler);
  return app;
}

if (require.main === module) {
  createApp()
    .then((app) => {
      app.listen(config.port, () => {
        console.log(`LMS API rodando na porta ${config.port}...`);
      });
    })
    .catch((err) => {
      console.error('Falha ao iniciar a aplicação:', err);
      process.exit(1);
    });
}

module.exports = { createApp };
