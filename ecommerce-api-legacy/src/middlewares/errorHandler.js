'use strict';

/* eslint-disable no-unused-vars */
module.exports = (err, req, res, next) => {
    // 4 args = error middleware. `next` é necessário para Express identificar.
    console.error('[ERROR]', err);
    res.status(500).json({ error: 'Internal server error' });
};
