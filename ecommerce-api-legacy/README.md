# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express, refatorada para MVC pela
skill `refactor-arch` (`.claude/skills/refactor-arch/`). Relatório de
auditoria em `../reports/audit-project-2.md`.

## Estrutura (MVC)

```text
src/
├── app.js                  # entry point (composition root)
├── config.js               # configuração via variáveis de ambiente
├── database.js             # SQLite com interface Promise + schema/seed
├── models/                 # user, course, enrollment/payment/audit, report
├── controllers/            # checkout, relatório financeiro, usuários
├── views/routes.js         # só declaração de rotas
├── middlewares/errorHandler.js
└── utils/password.js       # hash de senha com scrypt
```

## Como rodar

```bash
npm install
npm start
```

A aplicação sobe em `http://localhost:3000` (porta configurável via `PORT`).
O banco SQLite é em memória por padrão (`DATABASE_PATH`) e já carrega seeds
automaticamente no boot. Configuração por ambiente: ver `.env.example`.

Exemplos de requisições estão em `api.http` (contrato preservado do legado).
