'use strict';

const { getDb } = require('../lib/db');

exports.create = (action) =>
    getDb().run('INSERT INTO audit_logs (action) VALUES (?)', [action]);
