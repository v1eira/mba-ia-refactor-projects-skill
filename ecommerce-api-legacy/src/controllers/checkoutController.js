'use strict';

/**
 * Controller de checkout: valida a entrada, orquestra usuário → pagamento →
 * matrícula → auditoria numa transação. Contrato externo preservado
 * (campos `usr/eml/pwd/c_id/card` e respostas do legado).
 * Número de cartão e chave do gateway nunca são logados.
 */
const { ApiError } = require('../errors');
const { hashPassword } = require('../utils/password');
const UserModel = require('../models/userModel');
const CourseModel = require('../models/courseModel');
const EnrollmentModel = require('../models/enrollmentModel');

const DEFAULT_PASSWORD = '123456'; // compatível com o legado quando pwd é omitido

function createCheckoutController(db) {
  return async function checkout(req, res) {
    const userName = req.body.usr;
    const email = req.body.eml;
    const password = req.body.pwd;
    const courseId = req.body.c_id;
    const cardNumber = req.body.card;

    if (!userName || !email || !courseId || !cardNumber) {
      throw new ApiError('Bad Request', 400);
    }

    const course = await CourseModel.findActiveById(db, courseId);
    if (!course) {
      throw new ApiError('Curso não encontrado', 404);
    }

    // Regra do gateway simulado, preservada do legado: cartão iniciado
    // por "4" é aprovado; qualquer outro é recusado.
    const paymentStatus = String(cardNumber).startsWith('4') ? 'PAID' : 'DENIED';
    if (paymentStatus === 'DENIED') {
      throw new ApiError('Pagamento recusado', 400);
    }

    const enrollmentId = await db.transaction(async () => {
      let user = await UserModel.findByEmail(db, email);
      if (!user) {
        const passwordHash = await hashPassword(password || DEFAULT_PASSWORD);
        const userId = await UserModel.create(db, {
          name: userName,
          email,
          passwordHash,
        });
        user = { id: userId };
      }
      const newEnrollmentId = await EnrollmentModel.createEnrollment(db, user.id, courseId);
      await EnrollmentModel.createPayment(db, newEnrollmentId, course.price, paymentStatus);
      await EnrollmentModel.createAuditLog(
        db,
        `Checkout curso ${courseId} por ${user.id}`
      );
      return newEnrollmentId;
    });

    res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
  };
}

module.exports = { createCheckoutController };
