"""Views/Routes: apenas declaração de rotas ligando URL → controller.

Nenhuma regra de negócio, validação ou acesso a dados mora aqui.
"""

from flask import Blueprint


def criar_blueprint(produtos, usuarios, pedidos, sistema) -> Blueprint:
    bp = Blueprint("api", __name__)

    bp.add_url_rule("/", "index", sistema.index, methods=["GET"])
    bp.add_url_rule("/health", "health_check", sistema.health, methods=["GET"])

    bp.add_url_rule("/produtos", "listar_produtos", produtos.listar, methods=["GET"])
    bp.add_url_rule("/produtos/busca", "buscar_produtos", produtos.buscar_por_termo, methods=["GET"])
    bp.add_url_rule("/produtos/<int:produto_id>", "buscar_produto", produtos.buscar, methods=["GET"])
    bp.add_url_rule("/produtos", "criar_produto", produtos.criar, methods=["POST"])
    bp.add_url_rule("/produtos/<int:produto_id>", "atualizar_produto", produtos.atualizar, methods=["PUT"])
    bp.add_url_rule("/produtos/<int:produto_id>", "deletar_produto", produtos.deletar, methods=["DELETE"])

    bp.add_url_rule("/usuarios", "listar_usuarios", usuarios.listar, methods=["GET"])
    bp.add_url_rule("/usuarios/<int:usuario_id>", "buscar_usuario", usuarios.buscar, methods=["GET"])
    bp.add_url_rule("/usuarios", "criar_usuario", usuarios.criar, methods=["POST"])
    bp.add_url_rule("/login", "login", usuarios.login, methods=["POST"])

    bp.add_url_rule("/pedidos", "criar_pedido", pedidos.criar, methods=["POST"])
    bp.add_url_rule("/pedidos", "listar_todos_pedidos", pedidos.listar_todos, methods=["GET"])
    bp.add_url_rule(
        "/pedidos/usuario/<int:usuario_id>",
        "listar_pedidos_usuario",
        pedidos.listar_por_usuario,
        methods=["GET"],
    )
    bp.add_url_rule(
        "/pedidos/<int:pedido_id>/status",
        "atualizar_status_pedido",
        pedidos.atualizar_status,
        methods=["PUT"],
    )

    bp.add_url_rule("/relatorios/vendas", "relatorio_vendas", pedidos.relatorio_vendas, methods=["GET"])

    bp.add_url_rule("/admin/reset-db", "reset_database", sistema.reset_database, methods=["POST"])
    bp.add_url_rule("/admin/query", "executar_query", sistema.executar_query, methods=["POST"])

    return bp
