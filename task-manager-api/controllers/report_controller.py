"""Controller de relatórios e categorias, com agregações no banco (sem N+1)."""

import logging
from datetime import timedelta

from flask import jsonify, request
from sqlalchemy import case, func

from database import db
from errors import ApiError
from models.category import Category
from models.task import Task
from models.user import User
from utils.helpers import DEFAULT_COLOR, calculate_percentage, utcnow

logger = logging.getLogger(__name__)

PRIORITY_LABELS = {1: "critical", 2: "high", 3: "medium", 4: "low", 5: "minimal"}
HIGH_PRIORITY_MAX = 2
RECENT_WINDOW_DAYS = 7


class ReportController:
    def summary_report(self):
        now = utcnow()
        by_status = dict(
            db.session.query(Task.status, func.count(Task.id)).group_by(Task.status).all()
        )
        by_priority = dict(
            db.session.query(Task.priority, func.count(Task.id))
            .group_by(Task.priority)
            .all()
        )
        overdue_tasks = (
            Task.query.filter(
                Task.due_date.isnot(None),
                Task.due_date < now,
                Task.status.notin_(("done", "cancelled")),
            )
            .order_by(Task.due_date)
            .all()
        )
        since = now - timedelta(days=RECENT_WINDOW_DAYS)
        recent_created = Task.query.filter(Task.created_at >= since).count()
        recent_done = Task.query.filter(
            Task.status == "done", Task.updated_at >= since
        ).count()

        productivity_rows = (
            db.session.query(
                User.id,
                User.name,
                func.count(Task.id),
                func.sum(case((Task.status == "done", 1), else_=0)),
            )
            .outerjoin(Task, Task.user_id == User.id)
            .group_by(User.id)
            .order_by(User.id)
            .all()
        )
        user_productivity = [
            {
                "user_id": user_id,
                "user_name": user_name,
                "total_tasks": total,
                "completed_tasks": completed or 0,
                "completion_rate": calculate_percentage(completed or 0, total),
            }
            for user_id, user_name, total, completed in productivity_rows
        ]

        report = {
            "generated_at": str(now),
            "overview": {
                "total_tasks": sum(by_status.values()),
                "total_users": User.query.count(),
                "total_categories": Category.query.count(),
            },
            "tasks_by_status": {
                "pending": by_status.get("pending", 0),
                "in_progress": by_status.get("in_progress", 0),
                "done": by_status.get("done", 0),
                "cancelled": by_status.get("cancelled", 0),
            },
            "tasks_by_priority": {
                label: by_priority.get(priority, 0)
                for priority, label in PRIORITY_LABELS.items()
            },
            "overdue": {
                "count": len(overdue_tasks),
                "tasks": [
                    {
                        "id": task.id,
                        "title": task.title,
                        "due_date": str(task.due_date),
                        "days_overdue": (now - task.due_date).days,
                    }
                    for task in overdue_tasks
                ],
            },
            "recent_activity": {
                "tasks_created_last_7_days": recent_created,
                "tasks_completed_last_7_days": recent_done,
            },
            "user_productivity": user_productivity,
        }
        return jsonify(report), 200

    def user_report(self, user_id):
        user = db.session.get(User, user_id)
        if user is None:
            raise ApiError("Usuário não encontrado", 404)
        now = utcnow()
        by_status = dict(
            db.session.query(Task.status, func.count(Task.id))
            .filter(Task.user_id == user_id)
            .group_by(Task.status)
            .all()
        )
        total = sum(by_status.values())
        done = by_status.get("done", 0)
        high_priority = Task.query.filter(
            Task.user_id == user_id, Task.priority <= HIGH_PRIORITY_MAX
        ).count()
        overdue = Task.query.filter(
            Task.user_id == user_id,
            Task.due_date.isnot(None),
            Task.due_date < now,
            Task.status.notin_(("done", "cancelled")),
        ).count()
        report = {
            "user": {"id": user.id, "name": user.name, "email": user.email},
            "statistics": {
                "total_tasks": total,
                "done": done,
                "pending": by_status.get("pending", 0),
                "in_progress": by_status.get("in_progress", 0),
                "cancelled": by_status.get("cancelled", 0),
                "overdue": overdue,
                "high_priority": high_priority,
                "completion_rate": calculate_percentage(done, total),
            },
        }
        return jsonify(report), 200


class CategoryController:
    def list_categories(self):
        rows = (
            db.session.query(Category, func.count(Task.id))
            .outerjoin(Task, Task.category_id == Category.id)
            .group_by(Category.id)
            .order_by(Category.id)
            .all()
        )
        result = []
        for category, task_count in rows:
            data = category.to_dict()
            data["task_count"] = task_count
            result.append(data)
        return jsonify(result), 200

    def create_category(self):
        data = request.get_json(silent=True)
        if not data:
            raise ApiError("Dados inválidos")
        name = data.get("name")
        if not name:
            raise ApiError("Nome é obrigatório")
        category = Category(
            name=name,
            description=data.get("description", ""),
            color=data.get("color", DEFAULT_COLOR),
        )
        try:
            db.session.add(category)
            db.session.commit()
        except Exception:
            db.session.rollback()
            logger.exception("Erro ao criar categoria")
            raise ApiError("Erro ao criar categoria", 500)
        return jsonify(category.to_dict()), 201

    def update_category(self, category_id):
        category = db.session.get(Category, category_id)
        if category is None:
            raise ApiError("Categoria não encontrada", 404)
        data = request.get_json(silent=True) or {}
        if "name" in data:
            category.name = data["name"]
        if "description" in data:
            category.description = data["description"]
        if "color" in data:
            category.color = data["color"]
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            logger.exception("Erro ao atualizar categoria %s", category_id)
            raise ApiError("Erro ao atualizar", 500)
        return jsonify(category.to_dict()), 200

    def delete_category(self, category_id):
        category = db.session.get(Category, category_id)
        if category is None:
            raise ApiError("Categoria não encontrada", 404)
        try:
            db.session.delete(category)
            db.session.commit()
        except Exception:
            db.session.rollback()
            logger.exception("Erro ao deletar categoria %s", category_id)
            raise ApiError("Erro ao deletar", 500)
        return jsonify({"message": "Categoria deletada"}), 200
