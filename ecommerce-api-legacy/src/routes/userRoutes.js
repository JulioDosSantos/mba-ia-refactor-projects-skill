'use strict';

const express = require('express');

function buildUserRoutes(controller) {
    const router = express.Router();

    router.delete('/users/:id', async (req, res, next) => {
        try {
            const result = await controller.deleteById(req.params.id);
            if (result.status === 'invalid') return res.status(400).json({ error: result.message });
            if (result.status === 'not_found') return res.status(404).json({ error: 'Usuário não encontrado' });
            res.json(result.data);
        } catch (err) {
            next(err);
        }
    });

    return router;
}

module.exports = buildUserRoutes;
