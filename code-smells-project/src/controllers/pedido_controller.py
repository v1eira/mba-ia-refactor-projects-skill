"""Controller de pedidos e relatório de vendas."""

import logging

from flask import jsonify, request

from ..errors import ApiError

logger = logging.getLogger(__name__)

STATUS_VALIDOS = ["pendente", "aprovado", "enviado", "entregue", "cancelado"]


class PedidoController:
    def __init__(self, pedidos):
        self.pedidos = pedidos

    def criar(self):
        dados = request.get_json(silent=True)
        if not dados:
            raise ApiError("Dados inválidos")
        usuario_id = dados.get("usuario_id")
        itens = dados.get("itens", [])
        if not usuario_id:
            raise ApiError("Usuario ID é obrigatório")
        if not itens:
            raise ApiError("Pedido deve ter pelo menos 1 item")
        resultado = self.pedidos.criar(usuario_id, itens)
        # Notificações: ponto de integração real (e-mail/SMS/push) fica atrás
        # de um serviço; aqui apenas registramos o evento, sem print solto.
        logger.info(
            "Pedido %s criado para usuário %s — notificar cliente",
            resultado["pedido_id"],
            usuario_id,
        )
        return (
            jsonify(
                {
                    "dados": resultado,
                    "sucesso": True,
                    "mensagem": "Pedido criado com sucesso",
                }
            ),
            201,
        )

    def listar_todos(self):
        return jsonify({"dados": self.pedidos.listar_todos(), "sucesso": True}), 200

    def listar_por_usuario(self, usuario_id):
        dados = self.pedidos.listar_por_usuario(usuario_id)
        return jsonify({"dados": dados, "sucesso": True}), 200

    def atualizar_status(self, pedido_id):
        dados = request.get_json(silent=True) or {}
        novo_status = dados.get("status", "")
        if novo_status not in STATUS_VALIDOS:
            raise ApiError("Status inválido")
        self.pedidos.atualizar_status(pedido_id, novo_status)
        if novo_status == "aprovado":
            logger.info("Pedido %s aprovado — preparar envio", pedido_id)
        elif novo_status == "cancelado":
            logger.info("Pedido %s cancelado — devolver estoque", pedido_id)
        return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200

    def relatorio_vendas(self):
        return jsonify({"dados": self.pedidos.relatorio_vendas(), "sucesso": True}), 200
