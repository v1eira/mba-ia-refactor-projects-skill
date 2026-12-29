"""Model de produtos: todo o acesso à tabela `produtos`, parametrizado."""

CAMPOS = "id, nome, descricao, preco, estoque, categoria, ativo, criado_em"


def _to_dict(row) -> dict:
    return {campo.strip(): row[campo.strip()] for campo in CAMPOS.split(",")}


class ProdutoModel:
    def __init__(self, db):
        self.db = db

    def listar(self) -> list:
        rows = self.db.query_all(f"SELECT {CAMPOS} FROM produtos")
        return [_to_dict(row) for row in rows]

    def buscar_por_id(self, produto_id: int):
        row = self.db.query_one(
            f"SELECT {CAMPOS} FROM produtos WHERE id = ?", (produto_id,)
        )
        return _to_dict(row) if row else None

    def buscar(self, termo="", categoria=None, preco_min=None, preco_max=None) -> list:
        sql = f"SELECT {CAMPOS} FROM produtos WHERE 1=1"
        params = []
        if termo:
            sql += " AND (nome LIKE ? OR descricao LIKE ?)"
            params.extend([f"%{termo}%", f"%{termo}%"])
        if categoria:
            sql += " AND categoria = ?"
            params.append(categoria)
        if preco_min is not None:
            sql += " AND preco >= ?"
            params.append(preco_min)
        if preco_max is not None:
            sql += " AND preco <= ?"
            params.append(preco_max)
        return [_to_dict(row) for row in self.db.query_all(sql, tuple(params))]

    def criar(self, nome, descricao, preco, estoque, categoria) -> int:
        return self.db.execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria)"
            " VALUES (?, ?, ?, ?, ?)",
            (nome, descricao, preco, estoque, categoria),
        )

    def atualizar(self, produto_id, nome, descricao, preco, estoque, categoria) -> None:
        self.db.execute(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?,"
            " categoria = ? WHERE id = ?",
            (nome, descricao, preco, estoque, categoria, produto_id),
        )

    def deletar(self, produto_id: int) -> None:
        self.db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
