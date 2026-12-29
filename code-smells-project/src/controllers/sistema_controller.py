"""Controller de sistema: índice, health check e endpoints administrativos.

Os endpoints `/admin/*` existiam abertos no legado (reset do banco e SQL
arbitrário sem autenticação). Eles foram preservados apenas atrás de flag de
ambiente + token (`ENABLE_ADMIN_ENDPOINTS` + `ADMIN_TOKEN`); por padrão
respondem 403. O health check não expõe mais secret/caminho/debug.
"""

import logging

from flask import jsonify, request

from ..errors import ApiError

logger = logging.getLogger(__name__)


class SistemaController:
    def __init__(self, db, settings):
        self.db = db
        self.settings = settings

    def index(self):
        return jsonify(
            {
                "mensagem": "Bem-vindo à API da Loja",
                "versao": "1.0.0",
                "endpoints": {
                    "produtos": "/produtos",
                    "usuarios": "/usuarios",
                    "pedidos": "/pedidos",
                    "login": "/login",
                    "relatorios": "/relatorios/vendas",
                    "health": "/health",
                },
            }
        )

    def health(self):
        counts = {
            tabela: self.db.query_one(f"SELECT COUNT(*) AS n FROM {tabela}")["n"]
            for tabela in ("produtos", "usuarios", "pedidos")
        }
        return (
            jsonify(
                {"status": "ok", "database": "connected", "counts": counts, "versao": "1.0.0"}
            ),
            200,
        )

    def _exigir_admin(self):
        token = request.headers.get("X-Admin-Token", "")
        if (
            not self.settings.enable_admin_endpoints
            or not self.settings.admin_token
            or token != self.settings.admin_token
        ):
            raise ApiError("Não autorizado", 403)

    def reset_database(self):
        self._exigir_admin()
        self.db.reset()
        logger.warning("Banco de dados resetado via endpoint administrativo")
        return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200

    def executar_query(self):
        self._exigir_admin()
        dados = request.get_json(silent=True) or {}
        query = dados.get("sql", "")
        if not query:
            raise ApiError("Query não informada")
        if query.strip().upper().startswith("SELECT"):
            rows = self.db.query_all(query)
            return jsonify({"dados": [dict(row) for row in rows], "sucesso": True}), 200
        self.db.execute(query)
        return jsonify({"mensagem": "Query executada", "sucesso": True}), 200
