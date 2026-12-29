"""Model de pedidos: criação transacional e listagem com JOIN (sem N+1)."""

from ..errors import ApiError

# Faixas de desconto do relatório de vendas (antes: magic numbers soltos).
FAIXAS_DESCONTO = [(10_000, 0.10), (5_000, 0.05), (1_000, 0.02)]


class PedidoModel:
    def __init__(self, db):
        self.db = db

    def criar(self, usuario_id, itens) -> dict:
        """Valida estoque, cria pedido + itens e baixa estoque numa transação."""
        with self.db.transaction() as conn:
            total = 0.0
            produtos = {}
            for item in itens:
                produto = conn.execute(
                    "SELECT id, nome, preco, estoque FROM produtos WHERE id = ?",
                    (item["produto_id"],),
                ).fetchone()
                if produto is None:
                    raise ApiError(f"Produto {item['produto_id']} não encontrado")
                if produto["estoque"] < item["quantidade"]:
                    raise ApiError(f"Estoque insuficiente para {produto['nome']}")
                produtos[item["produto_id"]] = produto
                total += produto["preco"] * item["quantidade"]

            cursor = conn.execute(
                "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)",
                (usuario_id, total),
            )
            pedido_id = cursor.lastrowid

            for item in itens:
                produto = produtos[item["produto_id"]]
                conn.execute(
                    "INSERT INTO itens_pedido"
                    " (pedido_id, produto_id, quantidade, preco_unitario)"
                    " VALUES (?, ?, ?, ?)",
                    (pedido_id, item["produto_id"], item["quantidade"], produto["preco"]),
                )
                conn.execute(
                    "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
                    (item["quantidade"], item["produto_id"]),
                )

        return {"pedido_id": pedido_id, "total": total}

    def _listar(self, where_sql: str = "", params: tuple = ()) -> list:
        rows = self.db.query_all(
            """
            SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
                   i.produto_id, i.quantidade, i.preco_unitario,
                   pr.nome AS produto_nome
            FROM pedidos p
            LEFT JOIN itens_pedido i ON i.pedido_id = p.id
            LEFT JOIN produtos pr ON pr.id = i.produto_id
            """
            + where_sql
            + " ORDER BY p.id",
            params,
        )
        pedidos = {}
        for row in rows:
            pedido = pedidos.setdefault(
                row["id"],
                {
                    "id": row["id"],
                    "usuario_id": row["usuario_id"],
                    "status": row["status"],
                    "total": row["total"],
                    "criado_em": row["criado_em"],
                    "itens": [],
                },
            )
            if row["produto_id"] is not None:
                pedido["itens"].append(
                    {
                        "produto_id": row["produto_id"],
                        "produto_nome": row["produto_nome"] or "Desconhecido",
                        "quantidade": row["quantidade"],
                        "preco_unitario": row["preco_unitario"],
                    }
                )
        return list(pedidos.values())

    def listar_todos(self) -> list:
        return self._listar()

    def listar_por_usuario(self, usuario_id: int) -> list:
        return self._listar("WHERE p.usuario_id = ?", (usuario_id,))

    def atualizar_status(self, pedido_id: int, novo_status: str) -> None:
        self.db.execute(
            "UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id)
        )

    def relatorio_vendas(self) -> dict:
        row = self.db.query_one(
            """
            SELECT COUNT(*) AS total_pedidos,
                   COALESCE(SUM(total), 0) AS faturamento,
                   SUM(CASE WHEN status = 'pendente' THEN 1 ELSE 0 END) AS pendentes,
                   SUM(CASE WHEN status = 'aprovado' THEN 1 ELSE 0 END) AS aprovados,
                   SUM(CASE WHEN status = 'cancelado' THEN 1 ELSE 0 END) AS cancelados
            FROM pedidos
            """
        )
        total_pedidos = row["total_pedidos"]
        faturamento = row["faturamento"] or 0
        desconto = 0.0
        for limite, taxa in FAIXAS_DESCONTO:
            if faturamento > limite:
                desconto = faturamento * taxa
                break
        return {
            "total_pedidos": total_pedidos,
            "faturamento_bruto": round(faturamento, 2),
            "desconto_aplicavel": round(desconto, 2),
            "faturamento_liquido": round(faturamento - desconto, 2),
            "pedidos_pendentes": row["pendentes"] or 0,
            "pedidos_aprovados": row["aprovados"] or 0,
            "pedidos_cancelados": row["cancelados"] or 0,
            "ticket_medio": round(faturamento / total_pedidos, 2)
            if total_pedidos > 0
            else 0,
        }
