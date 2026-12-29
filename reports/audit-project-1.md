# Architecture Audit Report — code-smells-project

================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code
Domain:  E-commerce API (produtos, usuários, pedidos)
Architecture (before): Monolítica — rotas, regras e SQL em 4 arquivos, sem camadas

## Summary
CRITICAL: 4 | HIGH: 3 | MEDIUM: 3 | LOW: 2
Total: 12 findings

## Findings

### [CRITICAL] SQL Injection (queries por concatenação)
File: models.py:28, models.py:47-50, models.py:57-61, models.py:68, models.py:92, models.py:109-111, models.py:126-129, models.py:140, models.py:148-166, models.py:174, models.py:188-192, models.py:220-224, models.py:279-281, models.py:289-299
Description: Praticamente todas as queries são montadas concatenando entrada do usuário, incluindo o login (`email`/`senha`) e a busca com `LIKE`.
Impact: Bypass de autenticação e leitura/escrita arbitrária no banco.
Recommendation: Parametrizar todas as queries (`?` + tupla de parâmetros) nos models por domínio. Aplicado na Fase 3; tentativa de injection no login passou a retornar 401.

### [CRITICAL] Credenciais hardcoded e debug ligado
File: app.py:7-8, app.py:88, database.py:75-79
Description: `SECRET_KEY` literal no código, `DEBUG=True` e `debug=True` no `app.run`, usuários seed com senhas em texto puro.
Impact: Segredo vaza com o repositório; debugger exposto; senhas de seed reutilizáveis.
Recommendation: Configuração via ambiente (`src/config/settings.py` + `.env.example`), debug desligado por padrão e seed com hash. Aplicado.

### [CRITICAL] Endpoints administrativos destrutivos sem autenticação
File: app.py:47-78
Description: `POST /admin/reset-db` apaga todas as tabelas e `POST /admin/query` executa SQL arbitrário do body, sem nenhuma autenticação.
Impact: Qualquer pessoa na rede destrói ou exfiltra o banco.
Recommendation: Manter as rotas apenas atrás de flag de ambiente + token (`ENABLE_ADMIN_ENDPOINTS` + `ADMIN_TOKEN`); por padrão respondem 403. Aplicado (mudança de comportamento documentada como correção de segurança).

### [CRITICAL] Exposição de dados sensíveis na resposta
File: models.py:83, models.py:99, controllers.py:285-289
Description: Listagem/detalhe de usuários retornam o campo `senha`; o `/health` retorna `secret_key`, `db_path` e `debug`.
Impact: Vazamento direto de credenciais e de configuração interna.
Recommendation: Serialização pública sem senha e health check mínimo. Aplicado.

### [HIGH] God Module / responsabilidades misturadas
File: models.py:1-314, controllers.py:1-292
Description: Um único `models.py` concentra SQL, regra de negócio (estoque, desconto) e formatação de 4 domínios; `controllers.py` mistura validação, fluxo e notificações via print.
Impact: Impossível testar em isolamento; qualquer mudança afeta tudo.
Recommendation: Separar em `src/models/`, `src/controllers/`, `src/views/` por domínio. Aplicado.

### [HIGH] Senhas em texto puro
File: models.py:105-131, database.py:75-83
Description: Login compara senha em texto puro e o cadastro grava a senha como recebida.
Impact: Vazamento do banco expõe todas as senhas.
Recommendation: Hash com `werkzeug.security.generate_password_hash`/`check_password_hash` no cadastro, login e seed. Aplicado.

### [HIGH] Estado global mutável de banco
File: database.py:4-10
Description: Conexão única global (`db_connection`) compartilhada por toda a aplicação, sem ciclo de vida nem sincronização.
Impact: Concorrência insegura e testes interferindo entre si.
Recommendation: Classe `Database` criada no composition root e injetada nos models, com lock e transações. Aplicado.

### [MEDIUM] Queries N+1
File: models.py:171-233
Description: Listagem de pedidos faz query de itens por pedido e query de nome do produto por item (dois níveis de N+1), duplicada em duas funções.
Impact: Latência e carga crescem com o número de pedidos/itens.
Recommendation: Uma query com `LEFT JOIN` pedidos→itens→produtos e montagem em memória. Aplicado.

### [MEDIUM] Tratamento de erro vazante e repetido
File: controllers.py:10-12 e demais handlers (padrão repetido em todo o arquivo)
Description: Cada handler tem seu `try/except` retornando `str(e)` ao cliente.
Impact: Vazamento de detalhe interno e comportamento inconsistente.
Recommendation: Error handler centralizado (`src/middlewares/error_handler.py`) + `ApiError` de domínio. Aplicado.

### [MEDIUM] Duplicação de serialização e validação
File: models.py:12-21, models.py:31-40, models.py:304-313, controllers.py:24-96
Description: Montagem manual do dict de produto repetida 3 vezes; validação de produto duplicada em criar/atualizar.
Impact: Correção precisa ser feita em vários lugares; divergência inevitável.
Recommendation: Serializador único no model e validador único no controller. Aplicado.

### [LOW] Magic numbers
File: models.py:256-262, controllers.py:47-54
Description: Faixas de desconto (10000/5000/1000) e limites de nome/categorias como literais soltos.
Impact: Regra de negócio invisível e difícil de ajustar.
Recommendation: Constantes nomeadas (`FAIXAS_DESCONTO`, `CATEGORIAS_VALIDAS`, limites). Aplicado.

### [LOW] Logging improvisado e imports mortos
File: controllers.py:8, controllers.py:57, controllers.py:208-210, models.py:2, database.py:2
Description: `print` como observabilidade (incluindo "ENVIANDO EMAIL/SMS/PUSH") e imports não utilizados (`sqlite3` em models, `os` em database).
Impact: Sem rastreabilidade; ruído sobre o que é integração real.
Recommendation: `logging` com níveis e remoção dos imports mortos. Aplicado.

## Validation (Phase 3 result)
- Boot: `PORT=5001 DATABASE_PATH=/tmp/loja-test.db .venv/bin/python app.py` — subiu sem erros (Flask 3.1.1, debug off), banco criado e populado no boot.
- Endpoints tested:
  - GET / → 200; GET /health → 200 (sem secret/db_path/debug)
  - GET /produtos → 200 (10 itens seed); GET /produtos/1 → 200; GET /produtos/busca?q=mouse → 200 (1 item); GET /produtos/999 → 404
  - POST /produtos → 201; PUT /produtos/11 → 200; DELETE /produtos/11 → 200
  - GET /usuarios → 200 (sem campo senha); GET /usuarios/1 → 200; POST /usuarios → 201
  - POST /login (admin@loja.com) → 200; POST /login com tentativa de SQL injection → 401
  - POST /pedidos → 201 (total 299.8); GET /pedidos → 200; GET /pedidos/usuario/2 → 200 com itens; PUT /pedidos/1/status → 200
  - GET /relatorios/vendas → 200
  - POST /admin/query → 403 (gated por padrão); POST /admin/reset-db → 403 (gated por padrão)
- Anti-patterns remaining: nenhum dos 12 findings permanece no código refatorado. Listagem sem paginação não foi alterada para preservar o contrato original dos endpoints.
- Behavior changes: `/admin/*` exige flag + token; `/health` não expõe mais secret/caminho/debug; usuários não retornam mais o campo `senha`; senhas antigas em texto puro de um banco pré-existente não autenticam mais (banco novo/seed usa hash).

================================
Total: 12 findings
================================
