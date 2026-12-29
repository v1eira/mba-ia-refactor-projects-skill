'use strict';

/**
 * Configuração da aplicação: único lugar que lê variáveis de ambiente.
 * Defaults são apenas de desenvolvimento; segredos reais vêm do ambiente
 * (ver `.env.example`).
 */
const config = {
  port: Number(process.env.PORT || 3000),
  databasePath: process.env.DATABASE_PATH || ':memory:',
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || 'dev-only-placeholder',
  smtpUser: process.env.SMTP_USER || '',
};

module.exports = { config };
