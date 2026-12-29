'use strict';

/**
 * Acesso ao SQLite com interface Promise (async/await), eliminando a
 * pirâmide de callbacks do legado. Schema e seed de desenvolvimento são
 * criados no boot; a senha do usuário de exemplo é gravada com hash.
 */
const sqlite3 = require('sqlite3');
const { hashPassword } = require('./utils/password');

class Database {
  constructor(path) {
    this.raw = new sqlite3.Database(path);
  }

  run(sql, params = []) {
    const db = this.raw;
    return new Promise((resolve, reject) => {
      db.run(sql, params, function onRun(err) {
        if (err) reject(err);
        else resolve({ lastID: this.lastID, changes: this.changes });
      });
    });
  }

  get(sql, params = []) {
    return new Promise((resolve, reject) => {
      this.raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });
  }

  all(sql, params = []) {
    return new Promise((resolve, reject) => {
      this.raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });
  }

  /** Executa `fn` dentro de uma transação com commit/rollback. */
  async transaction(fn) {
    await this.run('BEGIN');
    try {
      const result = await fn();
      await this.run('COMMIT');
      return result;
    } catch (err) {
      await this.run('ROLLBACK');
      throw err;
    }
  }

  async init() {
    await this.run('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, email TEXT, pass TEXT)');
    await this.run('CREATE TABLE IF NOT EXISTS courses (id INTEGER PRIMARY KEY, title TEXT, price REAL, active INTEGER)');
    await this.run('CREATE TABLE IF NOT EXISTS enrollments (id INTEGER PRIMARY KEY, user_id INTEGER, course_id INTEGER)');
    await this.run('CREATE TABLE IF NOT EXISTS payments (id INTEGER PRIMARY KEY, enrollment_id INTEGER, amount REAL, status TEXT)');
    await this.run('CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, action TEXT, created_at DATETIME)');

    const existing = await this.get('SELECT COUNT(*) AS n FROM courses');
    if (existing.n === 0) {
      const seedPasswordHash = await hashPassword('123');
      await this.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', [
        'Leonan',
        'leonan@fullcycle.com.br',
        seedPasswordHash,
      ]);
      await this.run(
        "INSERT INTO courses (title, price, active) VALUES ('Clean Architecture', 997.00, 1), ('Docker', 497.00, 1)"
      );
      await this.run('INSERT INTO enrollments (user_id, course_id) VALUES (1, 1)');
      await this.run("INSERT INTO payments (enrollment_id, amount, status) VALUES (1, 997.00, 'PAID')");
    }
  }
}

module.exports = { Database };
