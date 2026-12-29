"""Model de usuários. A senha nunca sai daqui: gravada com hash e fora da
serialização pública."""

from werkzeug.security import check_password_hash, generate_password_hash


def _to_public_dict(row) -> dict:
    return {
        "id": row["id"],
        "nome": row["nome"],
        "email": row["email"],
        "tipo": row["tipo"],
        "criado_em": row["criado_em"],
    }


class UsuarioModel:
    def __init__(self, db):
        self.db = db

    def listar(self) -> list:
        rows = self.db.query_all(
            "SELECT id, nome, email, tipo, criado_em FROM usuarios"
        )
        return [_to_public_dict(row) for row in rows]

    def buscar_por_id(self, usuario_id: int):
        row = self.db.query_one(
            "SELECT id, nome, email, tipo, criado_em FROM usuarios WHERE id = ?",
            (usuario_id,),
        )
        return _to_public_dict(row) if row else None

    def criar(self, nome, email, senha, tipo="cliente") -> int:
        return self.db.execute(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            (nome, email, generate_password_hash(senha), tipo),
        )

    def autenticar(self, email, senha):
        row = self.db.query_one(
            "SELECT id, nome, email, senha, tipo, criado_em FROM usuarios"
            " WHERE email = ?",
            (email,),
        )
        if row is None or not check_password_hash(row["senha"], senha):
            return None
        return {
            "id": row["id"],
            "nome": row["nome"],
            "email": row["email"],
            "tipo": row["tipo"],
        }
