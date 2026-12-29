"""Controller de usuários e login."""

import logging

from flask import jsonify, request

from ..errors import ApiError

logger = logging.getLogger(__name__)


class UsuarioController:
    def __init__(self, usuarios):
        self.usuarios = usuarios

    def listar(self):
        return jsonify({"dados": self.usuarios.listar(), "sucesso": True}), 200

    def buscar(self, usuario_id):
        usuario = self.usuarios.buscar_por_id(usuario_id)
        if usuario is None:
            raise ApiError("Usuário não encontrado", 404)
        return jsonify({"dados": usuario, "sucesso": True}), 200

    def criar(self):
        dados = request.get_json(silent=True)
        if not dados:
            raise ApiError("Dados inválidos")
        nome = dados.get("nome", "")
        email = dados.get("email", "")
        senha = dados.get("senha", "")
        if not nome or not email or not senha:
            raise ApiError("Nome, email e senha são obrigatórios")
        usuario_id = self.usuarios.criar(nome, email, senha)
        logger.info("Usuário criado: %s", email)
        return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201

    def login(self):
        dados = request.get_json(silent=True) or {}
        email = dados.get("email", "")
        senha = dados.get("senha", "")
        if not email or not senha:
            raise ApiError("Email e senha são obrigatórios")
        usuario = self.usuarios.autenticar(email, senha)
        if usuario is None:
            logger.info("Login falhou: %s", email)
            return jsonify({"erro": "Email ou senha inválidos", "sucesso": False}), 401
        logger.info("Login bem-sucedido: %s", email)
        return (
            jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"}),
            200,
        )
