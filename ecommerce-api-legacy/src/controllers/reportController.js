'use strict';

const { getDb } = require('../lib/db');
const { PAYMENT_STATUS } = require('../config/constants');

class ReportController {
    /**
     * Relatório financeiro consolidado em uma única query (substitui o
     * callback hell de 4 níveis do AppManager.js antigo).
     */
    async financialReport() {
        const rows = await getDb().all(`
            SELECT
                c.id AS course_id, c.title AS course_title,
                u.name AS student_name,
                p.amount AS payment_amount, p.status AS payment_status
            FROM courses c
            LEFT JOIN enrollments e ON e.course_id = c.id
            LEFT JOIN users u ON u.id = e.user_id
            LEFT JOIN payments p ON p.enrollment_id = e.id
            ORDER BY c.id
        `);

        const byCourse = new Map();
        for (const r of rows) {
            if (!byCourse.has(r.course_id)) {
                byCourse.set(r.course_id, { course: r.course_title, revenue: 0, students: [] });
            }
            const entry = byCourse.get(r.course_id);
            if (r.student_name) {
                entry.students.push({
                    student: r.student_name,
                    paid: r.payment_amount || 0,
                });
                if (r.payment_status === PAYMENT_STATUS.PAID) {
                    entry.revenue += r.payment_amount;
                }
            }
        }
        return { status: 'ok', data: Array.from(byCourse.values()) };
    }
}

module.exports = ReportController;
