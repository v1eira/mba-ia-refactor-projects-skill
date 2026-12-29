"""Acesso ao banco SQLite.

Encapsula a conexão (sem estado global mutável): uma instância é criada no
composition root (`app.py`) e injetada nos models. Todas as queries dos
models usam parâmetros (`?`), nunca concatenação de entrada.
"""

import sqlite3
import threading
from contextlib import contextmanager

from werkzeug.security import generate_password_hash

SCHEMA = """
CREATE TABLE IF NOT EXISTS produtos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT,
    descricao TEXT,
    preco REAL,
    estoque INTEGER,
    categoria TEXT,
    ativo INTEGER DEFAULT 1,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT,
    email TEXT,
    senha TEXT,
    tipo TEXT DEFAULT 'cliente',
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS pedidos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER,
    status TEXT DEFAULT 'pendente',
    total REAL,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS itens_pedido (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_id INTEGER,
    produto_id INTEGER,
    quantidade INTEGER,
    preco_unitario REAL
);
"""

SEED_PRODUTOS = [
    ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
    ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
    ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
    ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
    ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
    ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
    ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
    ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
    ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
    ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
]

# Usuários de exemplo (apenas desenvolvimento). As senhas são gravadas com
# hash; os valores em texto puro existem só aqui para o seed local e estão
# documentados no README do projeto.
SEED_USUARIOS = [
    ("Admin", "admin@loja.com", "admin123", "admin"),
    ("João Silva", "joao@email.com", "123456", "cliente"),
    ("Maria Santos", "maria@email.com", "senha123", "cliente"),
]


class Database:
    def __init__(self, path: str):
        self._connection = sqlite3.connect(path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        self._init_schema_and_seed()

    def _init_schema_and_seed(self) -> None:
        with self._lock:
            self._connection.executescript(SCHEMA)
            count = self._connection.execute(
                "SELECT COUNT(*) FROM produtos"
            ).fetchone()[0]
            if count == 0:
                self._connection.executemany(
                    "INSERT INTO produtos (nome, descricao, preco, estoque, categoria)"
                    " VALUES (?, ?, ?, ?, ?)",
                    SEED_PRODUTOS,
                )
                self._connection.executemany(
                    "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                    [
                        (nome, email, generate_password_hash(senha), tipo)
                        for nome, email, senha, tipo in SEED_USUARIOS
                    ],
                )
            self._connection.commit()

    def query_all(self, sql: str, params: tuple = ()) -> list:
        with self._lock:
            return self._connection.execute(sql, params).fetchall()

    def query_one(self, sql: str, params: tuple = ()):
        with self._lock:
            return self._connection.execute(sql, params).fetchone()

    def execute(self, sql: str, params: tuple = ()) -> int:
        """Executa uma escrita e retorna o lastrowid."""
        with self._lock:
            cursor = self._connection.execute(sql, params)
            self._connection.commit()
            return cursor.lastrowid

    @contextmanager
    def transaction(self):
        """Agrupa escritas multi-tabela com commit/rollback atômicos."""
        with self._lock:
            try:
                yield self._connection
                self._connection.commit()
            except Exception:
                self._connection.rollback()
                raise

    def reset(self) -> None:
        with self.transaction() as conn:
            for table in ("itens_pedido", "pedidos", "produtos", "usuarios"):
                conn.execute(f"DELETE FROM {table}")
