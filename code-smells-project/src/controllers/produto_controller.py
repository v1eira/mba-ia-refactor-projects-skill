"""Controller de produtos: validação e fluxo; dados ficam no model."""

from flask import jsonify, request

from ..errors import ApiError

CATEGORIAS_VALIDAS = ["informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"]
NOME_MIN = 2
NOME_MAX = 200


class ProdutoController:
    def __init__(self, produtos):
        self.produtos = produtos

    @staticmethod
    def _validar_payload(dados) -> dict:
        if not dados:
            raise ApiError("Dados inválidos")
        for campo, mensagem in [
            ("nome", "Nome é obrigatório"),
            ("preco", "Preço é obrigatório"),
            ("estoque", "Estoque é obrigatório"),
        ]:
            if campo not in dados:
                raise ApiError(mensagem)
        nome = dados["nome"]
        preco = dados["preco"]
        estoque = dados["estoque"]
        categoria = dados.get("categoria", "geral")
        if preco < 0:
            raise ApiError("Preço não pode ser negativo")
        if estoque < 0:
            raise ApiError("Estoque não pode ser negativo")
        if len(nome) < NOME_MIN:
            raise ApiError("Nome muito curto")
        if len(nome) > NOME_MAX:
            raise ApiError("Nome muito longo")
        if categoria not in CATEGORIAS_VALIDAS:
            raise ApiError(f"Categoria inválida. Válidas: {CATEGORIAS_VALIDAS}")
        return {
            "nome": nome,
            "descricao": dados.get("descricao", ""),
            "preco": preco,
            "estoque": estoque,
            "categoria": categoria,
        }

    def listar(self):
        return jsonify({"dados": self.produtos.listar(), "sucesso": True}), 200

    def buscar(self, produto_id):
        produto = self.produtos.buscar_por_id(produto_id)
        if produto is None:
            raise ApiError("Produto não encontrado", 404)
        return jsonify({"dados": produto, "sucesso": True}), 200

    def buscar_por_termo(self):
        termo = request.args.get("q", "")
        categoria = request.args.get("categoria")
        preco_min = request.args.get("preco_min", type=float)
        preco_max = request.args.get("preco_max", type=float)
        resultados = self.produtos.buscar(termo, categoria, preco_min, preco_max)
        return (
            jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}),
            200,
        )

    def criar(self):
        dados = self._validar_payload(request.get_json(silent=True))
        produto_id = self.produtos.criar(**dados)
        return (
            jsonify(
                {"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}
            ),
            201,
        )

    def atualizar(self, produto_id):
        if self.produtos.buscar_por_id(produto_id) is None:
            raise ApiError("Produto não encontrado", 404)
        dados = self._validar_payload(request.get_json(silent=True))
        self.produtos.atualizar(produto_id, **dados)
        return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200

    def deletar(self, produto_id):
        if self.produtos.buscar_por_id(produto_id) is None:
            raise ApiError("Produto não encontrado", 404)
        self.produtos.deletar(produto_id)
        return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200
