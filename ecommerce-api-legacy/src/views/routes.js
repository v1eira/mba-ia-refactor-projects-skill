'use strict';

/** Views/Routes: apenas declaração de rotas ligando URL → controller. */
const express = require('express');
const { asyncHandler } = require('../middlewares/errorHandler');
const { createCheckoutController } = require('../controllers/checkoutController');
const { createReportController } = require('../controllers/reportController');
const { createUserController } = require('../controllers/userController');

function createRouter(db) {
  const router = express.Router();
  const users = createUserController(db);

  router.post('/api/checkout', asyncHandler(createCheckoutController(db)));
  router.get('/api/admin/financial-report', asyncHandler(createReportController(db)));
  router.delete('/api/users/:id', asyncHandler(users.deleteUser));

  return router;
}

module.exports = { createRouter };
