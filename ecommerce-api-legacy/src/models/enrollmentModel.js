'use strict';

/** Models de matrícula, pagamento e auditoria do checkout. */

async function createEnrollment(db, userId, courseId) {
  const { lastID } = await db.run(
    'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)',
    [userId, courseId]
  );
  return lastID;
}

async function createPayment(db, enrollmentId, amount, status) {
  const { lastID } = await db.run(
    'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
    [enrollmentId, amount, status]
  );
  return lastID;
}

async function createAuditLog(db, action) {
  await db.run("INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))", [
    action,
  ]);
}

module.exports = { createEnrollment, createPayment, createAuditLog };
