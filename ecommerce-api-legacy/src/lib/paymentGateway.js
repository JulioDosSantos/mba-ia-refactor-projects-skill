'use strict';

const { PAYMENT_STATUS, VISA_PREFIX, LAST_4_DIGITS } = require('../config/constants');

/**
 * Stub do gateway de pagamento.
 *
 * Por que uma classe injetável: em produção, a implementação real chamará
 * o SDK do gateway (Stripe / Pagar.me / etc). Em dev/teste, o stub aprova
 * apenas cartões com prefixo 4. O controller depende dessa interface,
 * não de uma decisão hardcoded sobre o cartão.
 */
class PaymentGateway {
    constructor(secretKey) {
        this.secretKey = secretKey;
    }

    static maskCard(cardNumber) {
        if (!cardNumber || cardNumber.length < LAST_4_DIGITS) return '****';
        return '**** **** **** ' + cardNumber.slice(-LAST_4_DIGITS);
    }

    async charge({ cardNumber, amount }) {
        const status = cardNumber.startsWith(VISA_PREFIX)
            ? PAYMENT_STATUS.PAID
            : PAYMENT_STATUS.DENIED;
        return { status, amount, cardLast4: cardNumber.slice(-LAST_4_DIGITS) };
    }
}

module.exports = PaymentGateway;
