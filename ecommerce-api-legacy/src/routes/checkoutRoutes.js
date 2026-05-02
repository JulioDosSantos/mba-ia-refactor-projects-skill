'use strict';

const express = require('express');

function buildCheckoutRoutes(controller) {
    const router = express.Router();

    router.post('/checkout', async (req, res, next) => {
        try {
            const result = await controller.checkout(req.body || {});
            switch (result.status) {
                case 'invalid':
                    return res.status(400).json({ errors: result.errors });
                case 'not_found':
                    return res.status(404).send(result.message);
                case 'payment_denied':
                    return res.status(400).send(result.message);
                case 'ok':
                    return res.status(200).json(result.data);
                default:
                    return next(new Error('Unknown checkout result'));
            }
        } catch (err) {
            next(err);
        }
    });

    return router;
}

module.exports = buildCheckoutRoutes;
