'use strict';

const { getDb } = require('../lib/db');

exports.create = async ({ userId, courseId }) => {
    const result = await getDb().run(
        'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)',
        [userId, courseId],
    );
    return result.lastID;
};

exports.findByCourseId = (courseId) =>
    getDb().all('SELECT * FROM enrollments WHERE course_id = ?', [courseId]);
