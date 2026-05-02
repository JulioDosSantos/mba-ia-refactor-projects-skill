'use strict';

require('dotenv').config();

const required = (name, fallback) => {
    const v = process.env[name];
    if (v !== undefined && v !== '') return v;
    if (fallback !== undefined) return fallback;
    throw new Error(`Env var "${name}" is required`);
};

const settings = {
    port: parseInt(process.env.PORT || '3000', 10),
    dbPath: process.env.DB_PATH || ':memory:',
    paymentGatewayKey: required('PAYMENT_GATEWAY_KEY', 'pk_test_dev_only'),
    smtpUser: process.env.SMTP_USER || 'no-reply@example.com',
    bcryptRounds: parseInt(process.env.BCRYPT_ROUNDS || '10', 10),
    nodeEnv: process.env.NODE_ENV || 'development',
};

module.exports = settings;
