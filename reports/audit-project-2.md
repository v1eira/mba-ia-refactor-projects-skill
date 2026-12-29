# Architecture Audit Report — ecommerce-api-legacy

================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   Node.js + Express 4
Files:   3 analyzed | ~180 lines of code
Domain:  LMS API (usuários, cursos, matrículas, pagamentos, checkout)
Architecture (before): God Class única (AppManager) com rotas, SQL, pagamento e auditoria

## Summary
CRITICAL: 2 | HIGH: 4 | MEDIUM: 3 | LOW: 2
Total: 11 findings

## Findings

### [CRITICAL] Credenciais e chaves hardcoded
File: src/utils.js:1-7
Description: Objeto `config` com usuário/senha de banco, chave de gateway de pagamento e usuário SMTP literais no código.
Impact: Segredos vazam com o repositório; rotação exige deploy.
Recommendation: Configuração via ambiente (`src/config.js` + `.env.example`), defaults só de desenvolvimento. Aplicado.

### [CRITICAL] Cartão e chave de gateway logados
File: src/AppManager.js:45
Description: O checkout faz `console.log` do número completo do cartão junto da chave do gateway.
Impact: Dado de pagamento e segredo persistem em log.
Recommendation: Nunca logar cartão/chave. Aplicado — o log de boot/checkout não contém nenhum dos dois.

### [HIGH] God Class (AppManager)
File: src/AppManager.js:4-141
Description: Uma classe concentra criação do schema, seed, registro de rotas, regra de checkout, relatório financeiro e delete de usuário.
Impact: Impossível testar em isolamento; qualquer mudança afeta tudo.
Recommendation: Separar em models/controllers/views/middlewares. Aplicado.

### [HIGH] Criptografia de senha fraca/caseira
File: src/utils.js:17-23, src/AppManager.js:18, src/AppManager.js:68
Description: `badCrypto` é base64 repetido e truncado (reversível); usuário seed gravado com senha em texto puro.
Impact: Senhas quebráveis trivialmente se o banco vazar.
Recommendation: `crypto.scrypt` com salt aleatório (`src/utils/password.js`), inclusive no seed. Aplicado.

### [HIGH] Callback hell
File: src/AppManager.js:28-78, src/AppManager.js:80-129
Description: Checkout aninha 5 níveis de callbacks com `self = this`; relatório usa contadores manuais de pendências.
Impact: Fluxo ilegível, erro inconsistente, bugs de ordem.
Recommendation: Wrapper Promise sobre o sqlite3 + controllers `async/await` lineares. Aplicado. (É também a correção da API deprecated de callbacks do driver.)

### [HIGH] Estado global mutável
File: src/utils.js:9-15
Description: `globalCache` e `totalRevenue` globais exportados e mutados via `logAndCache`, sem invalidação.
Impact: Vazamento de memória e estado compartilhado imprevisível entre requisições.
Recommendation: Remover o cache global (era só enfeite; a auditoria já persiste em `audit_logs`). Aplicado.

### [MEDIUM] Queries N+1 no relatório financeiro
File: src/AppManager.js:89-127
Description: Para cada curso, query de matrículas; para cada matrícula, query de usuário e de pagamento.
Impact: Latência cresce com cursos × matrículas.
Recommendation: Uma query com `LEFT JOIN` e agregação em memória. Aplicado.

### [MEDIUM] Sem transação e delete deixando órfãos
File: src/AppManager.js:50-63, src/AppManager.js:131-137
Description: Matrícula, pagamento e auditoria são inserts sequenciais sem transação; o delete de usuário admite na própria resposta que matrículas/pagamentos "ficaram sujos no banco".
Impact: Banco inconsistente em falha parcial e após deletes.
Recommendation: Transação no checkout e delete transacional de pagamentos→matrículas→usuário. Aplicado.

### [MEDIUM] Validação e erros inconsistentes
File: src/AppManager.js:35-41, src/AppManager.js:48-55
Description: Validação mínima (presença) sem formato de e-mail/cartão; erros como texto solto ("Erro DB", "Erro Matrícula") sem padronização.
Impact: Dados inválidos persistem; cliente não consegue tratar erros de forma uniforme.
Recommendation: Validação no controller e error handler centralizado mantendo status/mensagens do contrato original. Aplicado.

### [LOW] Nomenclatura críptica
File: src/AppManager.js:29-33
Description: Campos renomeados para `u`, `e`, `p`, `cid`, `cc` dentro do handler.
Impact: Leitura lenta e erro de manutenção.
Recommendation: Nomes de domínio (`userName`, `email`, `courseId`, `cardNumber`), mantendo os campos externos do payload. Aplicado.

### [LOW] Magic strings e logging improvisado
File: src/AppManager.js:46, src/utils.js:13
Description: Regra de aprovação do cartão como literal solto no meio do handler e `console.log` como observabilidade.
Impact: Regra invisível; log sem nível nem controle.
Recommendation: Regra documentada no controller e remoção dos logs improvisados. Aplicado.

## Validation (Phase 3 result)
- Boot: `PORT=3001 node src/app.js` — subiu sem erros ("LMS API rodando na porta 3001..."), SQLite em memória com seed.
- Endpoints tested:
  - POST /api/checkout (cartão 4111...) → 200 `{"msg":"Sucesso","enrollment_id":2}`
  - POST /api/checkout (cartão 5111...) → 400 "Pagamento recusado"
  - POST /api/checkout (curso 999) → 404 "Curso não encontrado"
  - POST /api/checkout (payload incompleto) → 400 "Bad Request"
  - GET /api/admin/financial-report → 200 com receita por curso (997 e 497 após o checkout)
  - DELETE /api/users/1 → 200; relatório após o delete mostra o curso sem alunos/receita (sem órfãos)
- Anti-patterns remaining: nenhum dos 11 findings permanece. A regra simulada do gateway (cartão começando com "4" aprova) foi preservada por ser o comportamento original.
- Behavior changes: mensagem do DELETE mudou para refletir a limpeza transacional ("Usuário deletado com suas matrículas e pagamentos."); cartão/chave não são mais logados.

================================
Total: 11 findings
================================
