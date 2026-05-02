'use strict';

const express = require('express');

function buildReportRoutes(controller) {
    const router = express.Router();

    router.get('/admin/financial-report', async (req, res, next) => {
        try {
            const result = await controller.financialReport();
            res.json(result.data);
        } catch (err) {
            next(err);
        }
    });

    return router;
}

module.exports = buildReportRoutes;
