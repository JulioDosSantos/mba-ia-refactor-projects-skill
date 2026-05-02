'use strict';

const { getDb } = require('../lib/db');

exports.findActiveById = (id) =>
    getDb().get('SELECT * FROM courses WHERE id = ? AND active = 1', [id]);

exports.listAll = () => getDb().all('SELECT * FROM courses');
