'use strict';

/** Controller de usuários. */
const UserModel = require('../models/userModel');

function createUserController(db) {
  return {
    async deleteUser(req, res) {
      await UserModel.deleteWithEnrollments(db, req.params.id);
      res.send('Usuário deletado com suas matrículas e pagamentos.');
    },
  };
}

module.exports = { createUserController };
