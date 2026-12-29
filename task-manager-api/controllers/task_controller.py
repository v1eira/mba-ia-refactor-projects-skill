"""Controller de tasks: validação e fluxo; queries agregadas/eager (sem N+1)."""

import logging

from flask import jsonify, request
from sqlalchemy import func
from sqlalchemy.orm import joinedload

from database import db
from errors import ApiError
from models.category import Category
from models.task import Task
from models.user import User
from utils.helpers import (
    MAX_TITLE_LENGTH,
    MIN_TITLE_LENGTH,
    VALID_STATUSES,
    calculate_percentage,
    parse_date,
    utcnow,
)

logger = logging.getLogger(__name__)


def _get_task_or_404(task_id) -> Task:
    task = db.session.get(Task, task_id)
    if task is None:
        raise ApiError("Task não encontrada", 404)
    return task


def _validar_referencias(user_id, category_id):
    if user_id and db.session.get(User, user_id) is None:
        raise ApiError("Usuário não encontrado", 404)
    if category_id and db.session.get(Category, category_id) is None:
        raise ApiError("Categoria não encontrada", 404)


def _parse_due_date(value):
    parsed = parse_date(value)
    if parsed is None:
        raise ApiError("Formato de data inválido. Use YYYY-MM-DD")
    return parsed


def _normalize_tags(tags):
    return ",".join(tags) if isinstance(tags, list) else tags


class TaskController:
    def list_tasks(self):
        tasks = (
            Task.query.options(joinedload(Task.user), joinedload(Task.category))
            .order_by(Task.id)
            .all()
        )
        result = []
        for task in tasks:
            data = task.to_dict(include_overdue=True)
            data["user_name"] = task.user.name if task.user else None
            data["category_name"] = task.category.name if task.category else None
            result.append(data)
        return jsonify(result), 200

    def get_task(self, task_id):
        task = _get_task_or_404(task_id)
        return jsonify(task.to_dict(include_overdue=True)), 200

    def create_task(self):
        data = request.get_json(silent=True)
        if not data:
            raise ApiError("Dados inválidos")
        title = data.get("title")
        if not title:
            raise ApiError("Título é obrigatório")
        if len(title) < MIN_TITLE_LENGTH:
            raise ApiError("Título muito curto")
        if len(title) > MAX_TITLE_LENGTH:
            raise ApiError("Título muito longo")
        status = data.get("status", "pending")
        if status not in VALID_STATUSES:
            raise ApiError("Status inválido")
        priority = data.get("priority", 3)
        if not Task.validate_priority(priority):
            raise ApiError("Prioridade deve ser entre 1 e 5")
        _validar_referencias(data.get("user_id"), data.get("category_id"))

        task = Task(
            title=title,
            description=data.get("description", ""),
            status=status,
            priority=priority,
            user_id=data.get("user_id"),
            category_id=data.get("category_id"),
        )
        if data.get("due_date"):
            task.due_date = _parse_due_date(data["due_date"])
        if data.get("tags"):
            task.tags = _normalize_tags(data["tags"])

        try:
            db.session.add(task)
            db.session.commit()
        except Exception:
            db.session.rollback()
            logger.exception("Erro ao criar task")
            raise ApiError("Erro ao criar task", 500)
        logger.info("Task criada: %s - %s", task.id, task.title)
        return jsonify(task.to_dict()), 201

    def update_task(self, task_id):
        task = _get_task_or_404(task_id)
        data = request.get_json(silent=True)
        if not data:
            raise ApiError("Dados inválidos")

        if "title" in data:
            if len(data["title"]) < MIN_TITLE_LENGTH:
                raise ApiError("Título muito curto")
            if len(data["title"]) > MAX_TITLE_LENGTH:
                raise ApiError("Título muito longo")
            task.title = data["title"]
        if "description" in data:
            task.description = data["description"]
        if "status" in data:
            if data["status"] not in VALID_STATUSES:
                raise ApiError("Status inválido")
            task.status = data["status"]
        if "priority" in data:
            if not Task.validate_priority(data["priority"]):
                raise ApiError("Prioridade deve ser entre 1 e 5")
            task.priority = data["priority"]
        if "user_id" in data or "category_id" in data:
            _validar_referencias(data.get("user_id"), data.get("category_id"))
            if "user_id" in data:
                task.user_id = data["user_id"]
            if "category_id" in data:
                task.category_id = data["category_id"]
        if "due_date" in data:
            task.due_date = _parse_due_date(data["due_date"]) if data["due_date"] else None
        if "tags" in data:
            task.tags = _normalize_tags(data["tags"])
        task.updated_at = utcnow()

        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            logger.exception("Erro ao atualizar task %s", task_id)
            raise ApiError("Erro ao atualizar", 500)
        logger.info("Task atualizada: %s", task.id)
        return jsonify(task.to_dict()), 200

    def delete_task(self, task_id):
        task = _get_task_or_404(task_id)
        try:
            db.session.delete(task)
            db.session.commit()
        except Exception:
            db.session.rollback()
            logger.exception("Erro ao deletar task %s", task_id)
            raise ApiError("Erro ao deletar", 500)
        logger.info("Task deletada: %s", task_id)
        return jsonify({"message": "Task deletada com sucesso"}), 200

    def search_tasks(self):
        query = request.args.get("q", "")
        status = request.args.get("status", "")
        priority = request.args.get("priority", "")
        user_id = request.args.get("user_id", "")

        tasks = Task.query
        if query:
            tasks = tasks.filter(
                db.or_(
                    Task.title.like(f"%{query}%"),
                    Task.description.like(f"%{query}%"),
                )
            )
        if status:
            tasks = tasks.filter(Task.status == status)
        try:
            if priority:
                tasks = tasks.filter(Task.priority == int(priority))
            if user_id:
                tasks = tasks.filter(Task.user_id == int(user_id))
        except ValueError:
            raise ApiError("Parâmetro de busca inválido")
        return jsonify([task.to_dict() for task in tasks.all()]), 200

    def task_stats(self):
        by_status = dict(
            db.session.query(Task.status, func.count(Task.id))
            .group_by(Task.status)
            .all()
        )
        total = sum(by_status.values())
        overdue = (
            Task.query.filter(
                Task.due_date.isnot(None),
                Task.due_date < utcnow(),
                Task.status.notin_(("done", "cancelled")),
            ).count()
        )
        done = by_status.get("done", 0)
        stats = {
            "total": total,
            "pending": by_status.get("pending", 0),
            "in_progress": by_status.get("in_progress", 0),
            "done": done,
            "cancelled": by_status.get("cancelled", 0),
            "overdue": overdue,
            "completion_rate": calculate_percentage(done, total),
        }
        return jsonify(stats), 200
