'use strict';

const sqlite3 = require('sqlite3').verbose();
const settings = require('../config/settings');

class Database {
    constructor(path) {
        this.db = new sqlite3.Database(path);
    }

    run(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.db.run(sql, params, function (err) {
                if (err) return reject(err);
                resolve({ lastID: this.lastID, changes: this.changes });
            });
        });
    }

    get(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.db.get(sql, params, (err, row) => {
                if (err) return reject(err);
                resolve(row || null);
            });
        });
    }

    all(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.db.all(sql, params, (err, rows) => {
                if (err) return reject(err);
                resolve(rows || []);
            });
        });
    }

    exec(sql) {
        return new Promise((resolve, reject) => {
            this.db.exec(sql, (err) => (err ? reject(err) : resolve()));
        });
    }

    async withTransaction(fn) {
        await this.run('BEGIN');
        try {
            const result = await fn(this);
            await this.run('COMMIT');
            return result;
        } catch (err) {
            await this.run('ROLLBACK');
            throw err;
        }
    }
}

let _instance = null;

function getDb() {
    if (!_instance) _instance = new Database(settings.dbPath);
    return _instance;
}

async function initSchema() {
    const db = getDb();
    await db.exec(`
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            price REAL NOT NULL,
            active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            course_id INTEGER NOT NULL REFERENCES courses(id),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            enrollment_id INTEGER NOT NULL REFERENCES enrollments(id) ON DELETE CASCADE,
            amount REAL NOT NULL,
            status TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    `);

    const existing = await db.get('SELECT COUNT(*) AS c FROM users');
    if (existing.c === 0) {
        const bcrypt = require('bcryptjs');
        const hash = bcrypt.hashSync('123', settings.bcryptRounds);
        await db.run(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ['Leonan', 'leonan@fullcycle.com.br', hash],
        );
        await db.run(
            "INSERT INTO courses (title, price, active) VALUES (?, ?, 1), (?, ?, 1)",
            ['Clean Architecture', 997.0, 'Docker', 497.0],
        );
        await db.run('INSERT INTO enrollments (user_id, course_id) VALUES (1, 1)');
        await db.run("INSERT INTO payments (enrollment_id, amount, status) VALUES (1, 997.0, 'PAID')");
    }
}

module.exports = { getDb, initSchema };
