'use strict';

const { getDb } = require('../lib/db');

exports.create = async ({ enrollmentId, amount, status }) => {
    const result = await getDb().run(
        'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
        [enrollmentId, amount, status],
    );
    return result.lastID;
};

exports.findByEnrollmentId = (enrollmentId) =>
    getDb().get('SELECT amount, status FROM payments WHERE enrollment_id = ?', [enrollmentId]);
