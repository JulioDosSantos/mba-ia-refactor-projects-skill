import re
from typing import Optional

from sqlalchemy import func

from config.constants import VALID_USER_ROLES, MIN_PASSWORD_LENGTH
from database import db
from models.task import Task
from models.user import User


EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$")


class UserController:
    def list_all(self) -> dict:
        rows = (
            db.session.query(User, func.count(Task.id))
            .outerjoin(Task, Task.user_id == User.id)
            .group_by(User.id)
            .all()
        )
        result = []
        for user, task_count in rows:
            data = user.to_dict()
            data["task_count"] = task_count
            result.append(data)
        return {"status": "ok", "data": result}

    def get_by_id(self, user_id: int) -> dict:
        user = User.query.get(user_id)
        if not user:
            return {"status": "not_found"}
        data = user.to_dict()
        data["tasks"] = [t.to_dict() for t in Task.query.filter_by(user_id=user_id).all()]
        return {"status": "ok", "data": data}

    def create(self, payload: Optional[dict]) -> dict:
        if not payload:
            return {"status": "invalid", "error": "Dados inválidos"}
        name = (payload.get("name") or "").strip()
        email = (payload.get("email") or "").strip()
        password = payload.get("password") or ""
        role = payload.get("role", "user")

        if not name:
            return {"status": "invalid", "error": "Nome é obrigatório"}
        if not email:
            return {"status": "invalid", "error": "Email é obrigatório"}
        if not EMAIL_REGEX.match(email):
            return {"status": "invalid", "error": "Email inválido"}
        if len(password) < MIN_PASSWORD_LENGTH:
            return {
                "status": "invalid",
                "error": f"Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres",
            }
        if role not in VALID_USER_ROLES:
            return {"status": "invalid", "error": "Role inválido"}

        if User.query.filter_by(email=email).first():
            return {"status": "conflict", "error": "Email já cadastrado"}

        user = User(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return {"status": "created", "data": user.to_dict()}

    def update(self, user_id: int, payload: Optional[dict]) -> dict:
        user = User.query.get(user_id)
        if not user:
            return {"status": "not_found"}
        if not payload:
            return {"status": "invalid", "error": "Dados inválidos"}

        if "name" in payload:
            user.name = payload["name"]
        if "email" in payload:
            email = (payload["email"] or "").strip()
            if not EMAIL_REGEX.match(email):
                return {"status": "invalid", "error": "Email inválido"}
            existing = User.query.filter_by(email=email).first()
            if existing and existing.id != user_id:
                return {"status": "conflict", "error": "Email já cadastrado"}
            user.email = email
        if "password" in payload:
            if len(payload["password"]) < MIN_PASSWORD_LENGTH:
                return {"status": "invalid", "error": "Senha muito curta"}
            user.set_password(payload["password"])
        if "role" in payload:
            if payload["role"] not in VALID_USER_ROLES:
                return {"status": "invalid", "error": "Role inválido"}
            user.role = payload["role"]
        if "active" in payload:
            user.active = bool(payload["active"])

        db.session.commit()
        return {"status": "ok", "data": user.to_dict()}

    def delete(self, user_id: int) -> dict:
        user = User.query.get(user_id)
        if not user:
            return {"status": "not_found"}
        Task.query.filter_by(user_id=user_id).delete()
        db.session.delete(user)
        db.session.commit()
        return {"status": "ok"}

    def list_tasks(self, user_id: int) -> dict:
        if not User.query.get(user_id):
            return {"status": "not_found"}
        tasks = Task.query.filter_by(user_id=user_id).all()
        result = []
        for t in tasks:
            data = t.to_dict()
            data["overdue"] = t.is_overdue()
            result.append(data)
        return {"status": "ok", "data": result}

    def login(self, payload: Optional[dict]) -> dict:
        if not payload:
            return {"status": "invalid", "error": "Dados inválidos"}
        email = (payload.get("email") or "").strip()
        password = payload.get("password") or ""
        if not email or not password:
            return {"status": "invalid", "error": "Email e senha são obrigatórios"}

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            return {"status": "unauthorized"}
        if not user.active:
            return {"status": "forbidden", "error": "Usuário inativo"}

        return {
            "status": "ok",
            "data": {
                "message": "Login realizado com sucesso",
                "user": user.to_dict(),
                "token": f"fake-jwt-token-{user.id}",
            },
        }
