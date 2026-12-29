# Architecture Audit Report — task-manager-api

================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 + Flask-SQLAlchemy 3.1.1
Files:   13 analyzed | ~1,160 lines of code
Domain:  Task Manager (usuários, tasks, categorias, relatórios)
Architecture (before): Camadas parciais (models/routes/services/utils), mas rotas concentram regra, validação e queries

## Summary
CRITICAL: 2 | HIGH: 3 | MEDIUM: 4 | LOW: 3
Total: 12 findings

## Findings

### [CRITICAL] Credenciais hardcoded
File: app.py:13, services/notification_service.py:7-10
Description: `SECRET_KEY` literal no `app.py` e host/usuário/senha SMTP literais no serviço de notificação (valores omitidos deste relatório).
Impact: Segredos vazam com o repositório.
Recommendation: Configuração via ambiente (`config/settings.py` + `.env.example`); SMTP sem credencial apenas registra em log. Aplicado.

### [CRITICAL] Hash de senha exposto na API
File: models/user.py:16-25, routes/user_routes.py:33, routes/user_routes.py:85, routes/user_routes.py:129, routes/user_routes.py:209
Description: `User.to_dict()` inclui o campo `password`, retornado em detalhe, criação, atualização e login.
Impact: Vazamento do hash de todos os usuários para qualquer chamador.
Recommendation: Serialização pública sem senha. Aplicado.

### [HIGH] Hash de senha fraco (MD5 sem salt)
File: models/user.py:27-32
Description: `set_password`/`check_password` usam MD5 puro.
Impact: Senhas quebráveis em segundos com rainbow tables/GPU.
Recommendation: `werkzeug.security.generate_password_hash`/`check_password_hash`. Aplicado (banco antigo com MD5 precisa de reseed/reset de senha).

### [HIGH] Fat routes (regra e query na rota)
File: routes/task_routes.py:11-63, routes/task_routes.py:85-154, routes/user_routes.py:42-90, routes/report_routes.py:12-101
Description: Handlers de rota com validação detalhada, montagem manual de dict, queries e agregações em memória; não há camada de controller.
Impact: Regra não reutilizável nem testável sem HTTP; arquivos de rota de 200-300 linhas.
Recommendation: Controllers por recurso e views finas (só declaração de rotas). Aplicado.

### [HIGH] Token de login previsível
File: routes/user_routes.py:207-211
Description: Login retorna `fake-jwt-token-<id>`, forjável por qualquer pessoa que saiba o id.
Impact: Autenticação decorativa; sessão falsificável.
Recommendation: Token assinado com a `SECRET_KEY` via itsdangerous. Aplicado.

### [MEDIUM] Queries N+1
File: routes/task_routes.py:41-57, routes/user_routes.py:22, routes/report_routes.py:53-68, routes/report_routes.py:157-165
Description: Nome de usuário/categoria buscado por task em loop; `task_count` via `len(u.tasks)` por usuário; produtividade e contagem por categoria com query por item.
Impact: Latência cresce com o volume de dados.
Recommendation: `joinedload`, `LEFT JOIN` + `GROUP BY` e agregações no banco. Aplicado.

### [MEDIUM] APIs deprecated
File: models/user.py:14, models/task.py:15-16, models/task.py:52, routes/task_routes.py:31, routes/task_routes.py:67, routes/user_routes.py:29, seed.py:66-75 (e demais ocorrências)
Description: `datetime.utcnow()` (deprecated no Python 3.12) espalhado por models/rotas/seed e `Model.query.get(id)` legado do SQLAlchemy em todas as rotas.
Impact: Warnings hoje, quebra em upgrade.
Recommendation: `datetime.now(timezone.utc)` via helper `utcnow()` e `db.session.get(Model, id)`. Aplicado.

### [MEDIUM] Tratamento de erro genérico
File: routes/task_routes.py:62-63, routes/task_routes.py:137-138, routes/task_routes.py:236-238, routes/user_routes.py:130-132, routes/report_routes.py:186-188
Description: `except:` pelado em vários handlers, engolindo qualquer erro e respondendo mensagem genérica sem log.
Impact: Bugs silenciosos e diagnóstico impossível.
Recommendation: Exceções específicas, rollback, log e error handler centralizado. Aplicado.

### [MEDIUM] Duplicação de validação/serialização e constantes ignoradas
File: utils/helpers.py:110-116, routes/task_routes.py:96-114, routes/task_routes.py:166-184, routes/user_routes.py:61-72
Description: `helpers.py` define constantes e `process_task_data`, mas as rotas reescrevem as regras com literais; serialização de task montada à mão em list/get/user-tasks.
Impact: Regras divergem entre create/update; correção em vários lugares.
Recommendation: Constantes como fonte única e `to_dict` reutilizado. Aplicado.

### [LOW] Magic numbers
File: routes/task_routes.py:96-114, routes/report_routes.py:24-28, routes/report_routes.py:45
Description: Limites de título/prioridade, janela de 7 dias e faixas de prioridade como literais.
Impact: Regra invisível e difícil de ajustar.
Recommendation: Constantes nomeadas em `utils/helpers.py`/controller. Aplicado.

### [LOW] Imports mortos e dependências não utilizadas
File: app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, utils/helpers.py:3-7, requirements.txt:4-5
Description: Imports sem uso em vários módulos e pacotes `marshmallow`/`requests` declarados sem nenhum import.
Impact: Ruído e superfície de ataque desnecessária.
Recommendation: Remover imports e dependências mortas. Aplicado.

### [LOW] Logging improvisado e debug ligado
File: app.py:34, routes/task_routes.py:149, routes/task_routes.py:153, routes/user_routes.py:83
Description: `app.run(debug=True)` fixo e `print` como observabilidade.
Impact: Debugger exposto; sem rastreabilidade.
Recommendation: Debug via ambiente (desligado por padrão) e `logging`. Aplicado.

## Validation (Phase 3 result)
- Boot: `DATABASE_URL=sqlite:////tmp/tasks-test.db .venv/bin/python seed.py` → "Seed concluído" (3 usuários, 4 categorias, 10 tasks); `PORT=5002 ... .venv/bin/python app.py` subiu sem erros, debug off.
- Endpoints tested:
  - GET / → 200; GET /health → 200
  - GET /tasks → 200 (com user_name/category_name/overdue); GET /tasks/1 → 200; GET /tasks/search?q=login → 200; GET /tasks/stats → 200; GET /tasks/999 → 404
  - POST /tasks → 201; PUT /tasks/11 → 200; DELETE /tasks/11 → 200
  - GET /users → 200 (com task_count, sem senha); GET /users/1 → 200; GET /users/1/tasks → 200
  - POST /users → 201; PUT /users/4 → 200; DELETE /users/4 → 200
  - POST /login (joao@email.com) → 200 com token assinado e usuário sem senha
  - GET /categories → 200 (com task_count); POST /categories → 201; PUT /categories/5 → 200; DELETE /categories/5 → 200
  - GET /reports/summary → 200; GET /reports/user/1 → 200
- Anti-patterns remaining: nenhum dos 12 findings permanece. Listagens continuam sem paginação para preservar o contrato original.
- Behavior changes: respostas de usuário não incluem mais `password`; token de login é assinado (formato diferente do fake anterior); senhas MD5 de banco pré-existente não autenticam mais (reseed/reset necessário); debug desligado por padrão.

================================
Total: 12 findings
================================
