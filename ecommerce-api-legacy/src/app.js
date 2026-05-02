'use strict';

const express = require('express');

const settings = require('./config/settings');
const { initSchema } = require('./lib/db');
const { CheckoutController } = require('./controllers/checkoutController');
const ReportController = require('./controllers/reportController');
const UserController = require('./controllers/userController');
const buildCheckoutRoutes = require('./routes/checkoutRoutes');
const buildReportRoutes = require('./routes/reportRoutes');
const buildUserRoutes = require('./routes/userRoutes');
const errorHandler = require('./middlewares/errorHandler');

async function createApp() {
    await initSchema();

    const checkoutController = new CheckoutController();
    const reportController = new ReportController();
    const userController = new UserController();

    const app = express();
    app.use(express.json());
    app.use('/api', buildCheckoutRoutes(checkoutController));
    app.use('/api', buildReportRoutes(reportController));
    app.use('/api', buildUserRoutes(userController));
    app.get('/health', (req, res) => res.json({ status: 'ok', env: settings.nodeEnv }));
    app.use(errorHandler);

    return app;
}

module.exports = { createApp };

if (require.main === module) {
    createApp()
        .then((app) => {
            app.listen(settings.port, () => {
                console.log(`LMS API running on port ${settings.port} (${settings.nodeEnv})`);
            });
        })
        .catch((err) => {
            console.error('Failed to start app:', err);
            process.exit(1);
        });
}
