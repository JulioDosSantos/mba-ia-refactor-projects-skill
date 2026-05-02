from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func

from config.constants import VALID_TASK_STATUSES, RECENT_DAYS_WINDOW
from database import db
from models.task import Task
from models.user import User
from models.category import Category


def _utcnow():
    return datetime.now(timezone.utc)


class ReportController:
    def summary(self) -> dict:
        total_tasks = Task.query.count()
        total_users = User.query.count()
        total_categories = Category.query.count()

        status_counts = {
            status: Task.query.filter_by(status=status).count()
            for status in VALID_TASK_STATUSES
        }

        priority_counts = {
            label: Task.query.filter_by(priority=p).count()
            for p, label in (
                (1, "critical"),
                (2, "high"),
                (3, "medium"),
                (4, "low"),
                (5, "minimal"),
            )
        }

        overdue_list = []
        now = _utcnow()
        for t in Task.query.all():
            if not t.is_overdue():
                continue
            due = t.due_date
            if due and due.tzinfo is None:
                due = due.replace(tzinfo=timezone.utc)
            overdue_list.append(
                {
                    "id": t.id,
                    "title": t.title,
                    "due_date": str(t.due_date),
                    "days_overdue": (now - due).days if due else 0,
                }
            )

        seven_days_ago = _utcnow() - timedelta(days=RECENT_DAYS_WINDOW)
        recent_tasks = Task.query.filter(Task.created_at >= seven_days_ago).count()
        recent_done = Task.query.filter(
            Task.status == "done", Task.updated_at >= seven_days_ago
        ).count()

        # Single GROUP BY query — substitui o N+1 do código antigo
        productivity_rows = (
            db.session.query(
                User.id,
                User.name,
                func.count(Task.id),
                func.sum((Task.status == "done").cast(db.Integer)),
            )
            .outerjoin(Task, Task.user_id == User.id)
            .group_by(User.id, User.name)
            .all()
        )
        user_stats = []
        for uid, name, total, completed in productivity_rows:
            total = total or 0
            completed = completed or 0
            user_stats.append(
                {
                    "user_id": uid,
                    "user_name": name,
                    "total_tasks": total,
                    "completed_tasks": completed,
                    "completion_rate": round((completed / total) * 100, 2) if total else 0,
                }
            )

        return {
            "status": "ok",
            "data": {
                "generated_at": str(_utcnow()),
                "overview": {
                    "total_tasks": total_tasks,
                    "total_users": total_users,
                    "total_categories": total_categories,
                },
                "tasks_by_status": status_counts,
                "tasks_by_priority": priority_counts,
                "overdue": {"count": len(overdue_list), "tasks": overdue_list},
                "recent_activity": {
                    "tasks_created_last_7_days": recent_tasks,
                    "tasks_completed_last_7_days": recent_done,
                },
                "user_productivity": user_stats,
            },
        }

    def per_user(self, user_id: int) -> dict:
        user = User.query.get(user_id)
        if not user:
            return {"status": "not_found"}

        tasks = Task.query.filter_by(user_id=user_id).all()
        counts = {s: 0 for s in VALID_TASK_STATUSES}
        overdue = 0
        high_priority = 0
        for t in tasks:
            counts[t.status] = counts.get(t.status, 0) + 1
            if t.priority <= 2:
                high_priority += 1
            if t.is_overdue():
                overdue += 1

        total = len(tasks)
        return {
            "status": "ok",
            "data": {
                "user": {"id": user.id, "name": user.name, "email": user.email},
                "statistics": {
                    "total_tasks": total,
                    **counts,
                    "overdue": overdue,
                    "high_priority": high_priority,
                    "completion_rate": round(counts["done"] / total * 100, 2) if total else 0,
                },
            },
        }


class CategoryController:
    def list_all(self) -> dict:
        rows = (
            db.session.query(Category, func.count(Task.id))
            .outerjoin(Task, Task.category_id == Category.id)
            .group_by(Category.id)
            .all()
        )
        result = []
        for cat, task_count in rows:
            data = cat.to_dict()
            data["task_count"] = task_count
            result.append(data)
        return {"status": "ok", "data": result}

    def create(self, payload: Optional[dict]) -> dict:
        if not payload:
            return {"status": "invalid", "error": "Dados inválidos"}
        name = (payload.get("name") or "").strip()
        if not name:
            return {"status": "invalid", "error": "Nome é obrigatório"}
        category = Category(
            name=name,
            description=payload.get("description", ""),
            color=payload.get("color", "#000000"),
        )
        db.session.add(category)
        db.session.commit()
        return {"status": "created", "data": category.to_dict()}

    def update(self, cat_id: int, payload: Optional[dict]) -> dict:
        category = Category.query.get(cat_id)
        if not category:
            return {"status": "not_found"}
        if not payload:
            return {"status": "invalid", "error": "Dados inválidos"}
        if "name" in payload:
            category.name = payload["name"]
        if "description" in payload:
            category.description = payload["description"]
        if "color" in payload:
            category.color = payload["color"]
        db.session.commit()
        return {"status": "ok", "data": category.to_dict()}

    def delete(self, cat_id: int) -> dict:
        category = Category.query.get(cat_id)
        if not category:
            return {"status": "not_found"}
        db.session.delete(category)
        db.session.commit()
        return {"status": "ok"}
