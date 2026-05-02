'use strict';

const { getDb } = require('../lib/db');

exports.findByEmail = (email) =>
    getDb().get('SELECT * FROM users WHERE email = ?', [email]);

exports.findById = (id) =>
    getDb().get('SELECT id, name, email, created_at FROM users WHERE id = ?', [id]);

exports.create = async ({ name, email, passwordHash }) => {
    const result = await getDb().run(
        'INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)',
        [name, email, passwordHash],
    );
    return result.lastID;
};

exports.deleteById = (id) =>
    getDb().run('DELETE FROM users WHERE id = ?', [id]);
