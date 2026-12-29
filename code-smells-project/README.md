# code-smells-project

API de E-commerce em Python/Flask, refatorada para MVC pela skill
`refactor-arch` (`.claude/skills/refactor-arch/`). Relatório de auditoria em
`../reports/audit-project-1.md`.

## Estrutura (MVC)

```text
app.py                        # entry point (composition root)
src/
├── config/settings.py        # configuração via variáveis de ambiente
├── database.py               # conexão SQLite encapsulada + schema/seed
├── models/                   # produto, usuário, pedido (queries parametrizadas)
├── controllers/              # validação e fluxo da aplicação
├── views/routes.py           # só declaração de rotas
└── middlewares/error_handler.py
```

## Como rodar

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000` (porta configurável via `PORT`).
O banco SQLite (`loja.db`, configurável via `DATABASE_PATH`) é criado
automaticamente no primeiro boot, já com produtos e usuários de exemplo
(senhas gravadas com hash). Usuário de desenvolvimento: `admin@loja.com` /
`admin123`.

Configuração por ambiente: ver `.env.example`. Os endpoints `/admin/*`
ficam desligados por padrão; para uso local, defina
`ENABLE_ADMIN_ENDPOINTS=true` e `ADMIN_TOKEN=<token>` e envie o header
`X-Admin-Token`.
