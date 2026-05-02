'use strict';

const bcrypt = require('bcryptjs');

const userModel = require('../models/userModel');
const courseModel = require('../models/courseModel');
const enrollmentModel = require('../models/enrollmentModel');
const paymentModel = require('../models/paymentModel');
const auditLogModel = require('../models/auditLogModel');
const { getDb } = require('../lib/db');
const settings = require('../config/settings');
const { PAYMENT_STATUS } = require('../config/constants');
const PaymentGateway = require('../lib/paymentGateway');

class CheckoutController {
    constructor({ paymentGateway } = {}) {
        this.paymentGateway = paymentGateway || new PaymentGateway(settings.paymentGatewayKey);
    }

    /**
     * Validação leve do payload. Retorna lista de erros (vazia = ok).
     * Aliases curtos do contrato HTTP foram alinhados ao domínio: name, email, password,
     * courseId, cardNumber. Os antigos (usr/eml/pwd/c_id/card) seguem aceitos por compat.
     */
    static normalizePayload(body) {
        const name = body.name ?? body.usr;
        const email = body.email ?? body.eml;
        const password = body.password ?? body.pwd;
        const courseId = body.courseId ?? body.c_id;
        const cardNumber = body.cardNumber ?? body.card;

        const errors = [];
        if (!name) errors.push('name é obrigatório');
        if (!email || !/^\S+@\S+\.\S+$/.test(email)) errors.push('email inválido');
        if (!password || password.length < 4) errors.push('password obrigatório (>=4 chars)');
        if (!Number.isInteger(parseInt(courseId, 10))) errors.push('courseId deve ser inteiro');
        if (!cardNumber || !/^\d{12,19}$/.test(cardNumber)) errors.push('cardNumber inválido');

        return { errors, payload: { name, email, password, courseId: parseInt(courseId, 10), cardNumber } };
    }

    async checkout(rawBody) {
        const { errors, payload } = CheckoutController.normalizePayload(rawBody);
        if (errors.length) return { status: 'invalid', errors };

        const course = await courseModel.findActiveById(payload.courseId);
        if (!course) return { status: 'not_found', message: 'Curso não encontrado' };

        const db = getDb();

        try {
            const result = await db.withTransaction(async () => {
                let user = await userModel.findByEmail(payload.email);
                if (!user) {
                    const passwordHash = await bcrypt.hash(payload.password, settings.bcryptRounds);
                    const userId = await userModel.create({
                        name: payload.name,
                        email: payload.email,
                        passwordHash,
                    });
                    user = { id: userId, name: payload.name, email: payload.email };
                }

                const charge = await this.paymentGateway.charge({
                    cardNumber: payload.cardNumber,
                    amount: course.price,
                });

                if (charge.status === PAYMENT_STATUS.DENIED) {
                    throw new PaymentDeniedError('Pagamento recusado');
                }

                const enrollmentId = await enrollmentModel.create({
                    userId: user.id,
                    courseId: course.id,
                });
                await paymentModel.create({
                    enrollmentId,
                    amount: course.price,
                    status: charge.status,
                });
                await auditLogModel.create(`Checkout curso ${course.id} por ${user.id}`);

                return { enrollmentId, courseTitle: course.title, cardLast4: charge.cardLast4 };
            });

            return { status: 'ok', data: { enrollment_id: result.enrollmentId, msg: 'Sucesso' } };
        } catch (err) {
            if (err instanceof PaymentDeniedError) {
                return { status: 'payment_denied', message: err.message };
            }
            throw err;
        }
    }
}

class PaymentDeniedError extends Error {}

module.exports = { CheckoutController, PaymentDeniedError };
