'use strict';

const { getDb } = require('../lib/db');

class UserController {
    /**
     * DELETE /api/users/:id
     * O FK ON DELETE CASCADE em enrollments+payments cuida da limpeza —
     * substitui o "deleta usuário e deixa lixo no banco" do AppManager.js antigo.
     */
    async deleteById(rawId) {
        const id = parseInt(rawId, 10);
        if (!Number.isInteger(id) || id <= 0) return { status: 'invalid', message: 'id inválido' };

        const db = getDb();
        return db.withTransaction(async () => {
            const result = await db.run('DELETE FROM users WHERE id = ?', [id]);
            if (result.changes === 0) return { status: 'not_found' };
            return { status: 'ok', data: { id, msg: 'Usuário e dados relacionados removidos' } };
        });
    }
}

module.exports = UserController;
