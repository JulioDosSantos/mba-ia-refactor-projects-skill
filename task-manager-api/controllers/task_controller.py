from datetime import datetime
from typing import Optional

from sqlalchemy.orm import joinedload

from config.constants import (
    MIN_TITLE_LENGTH, MAX_TITLE_LENGTH, MIN_PRIORITY, MAX_PRIORITY,
    DEFAULT_PRIORITY, VALID_TASK_STATUSES,
)
from database import db
from models.task import Task
from models.user import User
from models.category import Category


def _parse_due_date(value):
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


class TaskController:
    def list_all(self) -> dict:
        tasks = (
            Task.query.options(joinedload(Task.user), joinedload(Task.category))
            .all()
        )
        result = []
        for t in tasks:
            data = t.to_dict()
            data["overdue"] = t.is_overdue()
            data["user_name"] = t.user.name if t.user else None
            data["category_name"] = t.category.name if t.category else None
            result.append(data)
        return {"status": "ok", "data": result}

    def get_by_id(self, task_id: int) -> dict:
        task = Task.query.get(task_id)
        if not task:
            return {"status": "not_found"}
        data = task.to_dict()
        data["overdue"] = task.is_overdue()
        return {"status": "ok", "data": data}

    def create(self, payload: Optional[dict]) -> dict:
        if not payload:
            return {"status": "invalid", "error": "Dados inválidos"}
        title = (payload.get("title") or "").strip()
        if not title:
            return {"status": "invalid", "error": "Título é obrigatório"}
        if len(title) < MIN_TITLE_LENGTH:
            return {"status": "invalid", "error": "Título muito curto"}
        if len(title) > MAX_TITLE_LENGTH:
            return {"status": "invalid", "error": "Título muito longo"}

        status = payload.get("status", "pending")
        if status not in VALID_TASK_STATUSES:
            return {"status": "invalid", "error": "Status inválido"}

        priority = payload.get("priority", DEFAULT_PRIORITY)
        if not Task.is_valid_priority(priority):
            return {
                "status": "invalid",
                "error": f"Prioridade deve ser entre {MIN_PRIORITY} e {MAX_PRIORITY}",
            }

        user_id = payload.get("user_id")
        if user_id and not User.query.get(user_id):
            return {"status": "not_found", "error": "Usuário não encontrado"}

        category_id = payload.get("category_id")
        if category_id and not Category.query.get(category_id):
            return {"status": "not_found", "error": "Categoria não encontrada"}

        due_date_value = payload.get("due_date")
        if due_date_value:
            parsed = _parse_due_date(due_date_value)
            if parsed is None:
                return {"status": "invalid", "error": "Formato de data inválido"}
        else:
            parsed = None

        task = Task(
            title=title,
            description=payload.get("description", ""),
            status=status,
            priority=int(priority),
            user_id=user_id,
            category_id=category_id,
            due_date=parsed,
        )
        tags = payload.get("tags")
        if tags:
            task.tags = ",".join(tags) if isinstance(tags, list) else str(tags)

        db.session.add(task)
        db.session.commit()
        return {"status": "created", "data": task.to_dict()}

    def update(self, task_id: int, payload: Optional[dict]) -> dict:
        task = Task.query.get(task_id)
        if not task:
            return {"status": "not_found"}
        if not payload:
            return {"status": "invalid", "error": "Dados inválidos"}

        if "title" in payload:
            title = (payload["title"] or "").strip()
            if len(title) < MIN_TITLE_LENGTH:
                return {"status": "invalid", "error": "Título muito curto"}
            if len(title) > MAX_TITLE_LENGTH:
                return {"status": "invalid", "error": "Título muito longo"}
            task.title = title
        if "description" in payload:
            task.description = payload["description"]
        if "status" in payload:
            if payload["status"] not in VALID_TASK_STATUSES:
                return {"status": "invalid", "error": "Status inválido"}
            task.status = payload["status"]
        if "priority" in payload:
            if not Task.is_valid_priority(payload["priority"]):
                return {
                    "status": "invalid",
                    "error": f"Prioridade deve ser entre {MIN_PRIORITY} e {MAX_PRIORITY}",
                }
            task.priority = int(payload["priority"])
        if "user_id" in payload:
            if payload["user_id"] and not User.query.get(payload["user_id"]):
                return {"status": "not_found", "error": "Usuário não encontrado"}
            task.user_id = payload["user_id"]
        if "category_id" in payload:
            if payload["category_id"] and not Category.query.get(payload["category_id"]):
                return {"status": "not_found", "error": "Categoria não encontrada"}
            task.category_id = payload["category_id"]
        if "due_date" in payload:
            if payload["due_date"]:
                parsed = _parse_due_date(payload["due_date"])
                if parsed is None:
                    return {"status": "invalid", "error": "Formato de data inválido"}
                task.due_date = parsed
            else:
                task.due_date = None
        if "tags" in payload:
            tags = payload["tags"]
            task.tags = ",".join(tags) if isinstance(tags, list) else str(tags) if tags else None

        db.session.commit()
        return {"status": "ok", "data": task.to_dict()}

    def delete(self, task_id: int) -> dict:
        task = Task.query.get(task_id)
        if not task:
            return {"status": "not_found"}
        db.session.delete(task)
        db.session.commit()
        return {"status": "ok"}

    def search(self, query: str, status: str, priority: str, user_id: str) -> dict:
        q = Task.query
        if query:
            like = f"%{query}%"
            q = q.filter(db.or_(Task.title.like(like), Task.description.like(like)))
        if status:
            q = q.filter(Task.status == status)
        if priority:
            try:
                q = q.filter(Task.priority == int(priority))
            except (TypeError, ValueError):
                return {"status": "invalid", "error": "priority deve ser inteiro"}
        if user_id:
            try:
                q = q.filter(Task.user_id == int(user_id))
            except (TypeError, ValueError):
                return {"status": "invalid", "error": "user_id deve ser inteiro"}
        return {"status": "ok", "data": [t.to_dict() for t in q.all()]}

    def stats(self) -> dict:
        total = Task.query.count()
        counts = {
            status: Task.query.filter_by(status=status).count()
            for status in VALID_TASK_STATUSES
        }
        all_tasks = Task.query.all()
        overdue = sum(1 for t in all_tasks if t.is_overdue())
        completion_rate = round(counts["done"] / total * 100, 2) if total else 0
        return {
            "status": "ok",
            "data": {
                "total": total,
                **counts,
                "overdue": overdue,
                "completion_rate": completion_rate,
            },
        }
