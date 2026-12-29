# task-manager-api

API de Task Manager em Python/Flask, refatorada para MVC pela skill
`refactor-arch` (`.claude/skills/refactor-arch/`). Relatório de auditoria em
`../reports/audit-project-3.md`.

## Estrutura (MVC)

```text
app.py                        # entry point (composition root)
config/settings.py            # configuração via variáveis de ambiente
database.py                   # instância do SQLAlchemy
models/                       # user, task, category (ORM)
controllers/                  # tasks, users/login, reports, categories
views/                        # blueprints: só declaração de rotas
middlewares/error_handler.py  # error handling centralizado
services/notification_service.py
utils/helpers.py              # constantes e validação compartilhadas
seed.py                       # dados de exemplo
```

## Como rodar

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000` (porta configurável via `PORT`).
O `seed.py` popula o banco SQLite (`tasks.db`, configurável via
`DATABASE_URL`) com usuários, categorias e tasks de exemplo — rode-o antes
do primeiro boot. Senhas são gravadas com hash; usuário de desenvolvimento:
`joao@email.com` / `1234`. Configuração por ambiente: ver `.env.example`.
