'use strict';

/** Model de usuários: todo o acesso à tabela `users`. */

async function findByEmail(db, email) {
  return db.get('SELECT id, name, email FROM users WHERE email = ?', [email]);
}

async function create(db, { name, email, passwordHash }) {
  const { lastID } = await db.run(
    'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
    [name, email, passwordHash]
  );
  return lastID;
}

/**
 * Remove o usuário junto com matrículas e pagamentos, numa transação —
 * o legado deixava os registros órfãos no banco.
 */
async function deleteWithEnrollments(db, userId) {
  return db.transaction(async () => {
    await db.run(
      'DELETE FROM payments WHERE enrollment_id IN (SELECT id FROM enrollments WHERE user_id = ?)',
      [userId]
    );
    await db.run('DELETE FROM enrollments WHERE user_id = ?', [userId]);
    const { changes } = await db.run('DELETE FROM users WHERE id = ?', [userId]);
    return changes;
  });
}

module.exports = { findByEmail, create, deleteWithEnrollments };
