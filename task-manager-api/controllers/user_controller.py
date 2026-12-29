"""Controller de usuários e login.

O token de login deixou de ser um "fake-jwt-token-<id>" previsível: agora é
assinado com a SECRET_KEY (itsdangerous, dependência do Flask) e carrega o
id do usuário com expiração verificável.
"""

import logging

from flask import current_app, jsonify, request
from itsdangerous import URLSafeTimedSerializer
from sqlalchemy import func

from database import db
from errors import ApiError
from models.task import Task
from models.user import User
from utils.helpers import MIN_PASSWORD_LENGTH, VALID_ROLES, validate_email

logger = logging.getLogger(__name__)

TOKEN_SALT = "task-manager-login"


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=TOKEN_SALT)


def _get_user_or_404(user_id) -> User:
    user = db.session.get(User, user_id)
    if user is None:
        raise ApiError("Usuário não encontrado", 404)
    return user


class UserController:
    def list_users(self):
        rows = (
            db.session.query(User, func.count(Task.id))
            .outerjoin(Task, Task.user_id == User.id)
            .group_by(User.id)
            .order_by(User.id)
            .all()
        )
        result = []
        for user, task_count in rows:
            data = user.to_dict()
            data["task_count"] = task_count
            result.append(data)
        return jsonify(result), 200

    def get_user(self, user_id):
        user = _get_user_or_404(user_id)
        data = user.to_dict()
        data["tasks"] = [task.to_dict() for task in user.tasks]
        return jsonify(data), 200

    def create_user(self):
        data = request.get_json(silent=True)
        if not data:
            raise ApiError("Dados inválidos")
        name = data.get("name")
        email = data.get("email")
        password = data.get("password")
        role = data.get("role", "user")
        if not name:
            raise ApiError("Nome é obrigatório")
        if not email:
            raise ApiError("Email é obrigatório")
        if not password:
            raise ApiError("Senha é obrigatória")
        if not validate_email(email):
            raise ApiError("Email inválido")
        if len(password) < MIN_PASSWORD_LENGTH:
            raise ApiError(f"Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres")
        if User.query.filter_by(email=email).first():
            raise ApiError("Email já cadastrado", 409)
        if role not in VALID_ROLES:
            raise ApiError("Role inválido")

        user = User(name=name, email=email, role=role)
        user.set_password(password)
        try:
            db.session.add(user)
            db.session.commit()
        except Exception:
            db.session.rollback()
            logger.exception("Erro ao criar usuário")
            raise ApiError("Erro ao criar usuário", 500)
        logger.info("Usuário criado: %s - %s", user.id, user.name)
        return jsonify(user.to_dict()), 201

    def update_user(self, user_id):
        user = _get_user_or_404(user_id)
        data = request.get_json(silent=True)
        if not data:
            raise ApiError("Dados inválidos")
        if "name" in data:
            user.name = data["name"]
        if "email" in data:
            if not validate_email(data["email"]):
                raise ApiError("Email inválido")
            existing = User.query.filter_by(email=data["email"]).first()
            if existing and existing.id != user_id:
                raise ApiError("Email já cadastrado", 409)
            user.email = data["email"]
        if "password" in data:
            if len(data["password"]) < MIN_PASSWORD_LENGTH:
                raise ApiError("Senha muito curta")
            user.set_password(data["password"])
        if "role" in data:
            if data["role"] not in VALID_ROLES:
                raise ApiError("Role inválido")
            user.role = data["role"]
        if "active" in data:
            user.active = data["active"]
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            logger.exception("Erro ao atualizar usuário %s", user_id)
            raise ApiError("Erro ao atualizar", 500)
        return jsonify(user.to_dict()), 200

    def delete_user(self, user_id):
        user = _get_user_or_404(user_id)
        try:
            Task.query.filter_by(user_id=user_id).delete()
            db.session.delete(user)
            db.session.commit()
        except Exception:
            db.session.rollback()
            logger.exception("Erro ao deletar usuário %s", user_id)
            raise ApiError("Erro ao deletar", 500)
        logger.info("Usuário deletado: %s", user_id)
        return jsonify({"message": "Usuário deletado com sucesso"}), 200

    def list_user_tasks(self, user_id):
        _get_user_or_404(user_id)
        tasks = Task.query.filter_by(user_id=user_id).order_by(Task.id).all()
        result = []
        for task in tasks:
            data = task.to_dict(include_overdue=True)
            # Contrato original deste endpoint: subconjunto de campos.
            result.append(
                {
                    "id": data["id"],
                    "title": data["title"],
                    "description": data["description"],
                    "status": data["status"],
                    "priority": data["priority"],
                    "created_at": data["created_at"],
                    "due_date": data["due_date"],
                    "overdue": data["overdue"],
                }
            )
        return jsonify(result), 200

    def login(self):
        data = request.get_json(silent=True)
        if not data:
            raise ApiError("Dados inválidos")
        email = data.get("email")
        password = data.get("password")
        if not email or not password:
            raise ApiError("Email e senha são obrigatórios")
        user = User.query.filter_by(email=email).first()
        if user is None or not user.check_password(password):
            raise ApiError("Credenciais inválidas", 401)
        if not user.active:
            raise ApiError("Usuário inativo", 403)
        token = _serializer().dumps({"user_id": user.id})
        return (
            jsonify(
                {
                    "message": "Login realizado com sucesso",
                    "user": user.to_dict(),
                    "token": token,
                }
            ),
            200,
        )
