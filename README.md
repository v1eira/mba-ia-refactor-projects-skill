# Criação de Skills — Refatoração Arquitetural Automatizada

Skill agnóstica de tecnologia (`refactor-arch`) que analisa um projeto legado,
audita anti-patterns com arquivo/linha e severidade, pausa para confirmação
humana e refatora para MVC validando boot e endpoints. Aplicada aos 3
projetos deste repositório: `code-smells-project/` (Python/Flask),
`ecommerce-api-legacy/` (Node/Express) e `task-manager-api/` (Python/Flask
com camadas parciais). A skill está copiada, idêntica, dentro dos 3 projetos
em `.claude/skills/refactor-arch/`; os relatórios estão em `reports/`.

---

## Análise Manual

Problemas identificados na leitura manual do código original (antes de criar
a skill). Arquivo/linha referem-se ao código como recebido.

### Projeto 1 — code-smells-project (Python/Flask, e-commerce)

| Sev. | Problema | Onde | Por que importa |
|---|---|---|---|
| CRITICAL | SQL injection por concatenação em praticamente todas as queries, inclusive login e busca `LIKE` | `models.py:28`, `47-50`, `109-111`, `289-299` | Bypass de autenticação e acesso arbitrário ao banco |
| CRITICAL | Endpoints `/admin/reset-db` e `/admin/query` sem autenticação, executando DELETE e SQL arbitrário | `app.py:47-78` | Qualquer pessoa na rede destrói/exfiltra o banco |
| CRITICAL | `SECRET_KEY` hardcoded, debug ligado e senhas seed em texto puro | `app.py:7-8`, `app.py:88`, `database.py:75-79` | Segredo vaza com o repo; debugger exposto |
| HIGH | God module: `models.py` (314 linhas) mistura SQL, regra (estoque/desconto) e formatação de 4 domínios | `models.py:1-314` | Impossível testar em isolamento |
| HIGH | Senha retornada na API e secret exposto no `/health` | `models.py:83`, `controllers.py:285-289` | Vazamento direto de credencial/config |
| MEDIUM | N+1 em dois níveis na listagem de pedidos | `models.py:171-233` | Latência cresce com pedidos × itens |
| MEDIUM | `try/except` repetido em cada handler vazando `str(e)` | `controllers.py:10-12` e demais | Vazamento interno e inconsistência |
| LOW | Magic numbers nas faixas de desconto e limites | `models.py:256-262`, `controllers.py:47-54` | Regra de negócio invisível |
| LOW | `print` como log/notificação e imports mortos | `controllers.py:208-210`, `models.py:2` | Sem rastreabilidade |

### Projeto 2 — ecommerce-api-legacy (Node/Express, LMS com checkout)

| Sev. | Problema | Onde | Por que importa |
|---|---|---|---|
| CRITICAL | Credenciais e chave de gateway hardcoded | `src/utils.js:1-7` | Segredos vazam com o repo |
| CRITICAL | Número do cartão e chave do gateway escritos no log do checkout | `src/AppManager.js:45` | Dado de pagamento persiste em log |
| HIGH | God Class `AppManager`: schema, seed, rotas, checkout, relatório e delete | `src/AppManager.js:4-141` | Nada é testável em isolamento |
| HIGH | `badCrypto` (base64 repetido) e senha seed em texto puro | `src/utils.js:17-23`, `src/AppManager.js:18` | Senhas reversíveis/legíveis |
| MEDIUM | N+1 no relatório financeiro (curso → matrículas → usuário → pagamento) | `src/AppManager.js:89-127` | Latência cresce com os dados |
| MEDIUM | Checkout sem transação e delete deixando órfãos (admitido na resposta) | `src/AppManager.js:50-63`, `131-137` | Banco inconsistente |
| LOW | Nomes crípticos `u/e/p/cid/cc` | `src/AppManager.js:29-33` | Leitura lenta, erro de manutenção |
| LOW | Cache global mutável sem invalidação | `src/utils.js:9-15` | Memória e estado imprevisível |

### Projeto 3 — task-manager-api (Python/Flask, camadas parciais)

| Sev. | Problema | Onde | Por que importa |
|---|---|---|---|
| CRITICAL | `SECRET_KEY` e credenciais SMTP hardcoded | `app.py:13`, `services/notification_service.py:7-10` | Segredos vazam com o repo |
| CRITICAL | Hash de senha exposto em detalhe/criação/login | `models/user.py:21`, `routes/user_routes.py:33` | Vazamento de credencial |
| HIGH | MD5 sem salt para senha | `models/user.py:27-32` | Quebrável em segundos |
| HIGH | Token de login previsível (`fake-jwt-token-<id>`) | `routes/user_routes.py:210` | Sessão falsificável |
| HIGH | Fat routes: validação, query e agregação dentro dos handlers | `routes/task_routes.py:11-154`, `routes/report_routes.py:12-101` | Regra presa ao HTTP |
| MEDIUM | N+1 em listagem de tasks, contagens e relatórios | `routes/task_routes.py:41-57`, `routes/report_routes.py:53-68` | Latência cresce com os dados |
| MEDIUM | APIs deprecated: `datetime.utcnow()` e `Model.query.get()` | `models/task.py:15-16`, `routes/task_routes.py:67` | Quebra em upgrade |
| MEDIUM | `except:` pelado engolindo erros | `routes/task_routes.py:62`, `routes/user_routes.py:130` | Bugs silenciosos |
| LOW | Imports mortos e dependências não usadas (`marshmallow`, `requests`) | `app.py:7`, `requirements.txt:4-5` | Ruído e superfície de ataque |
| LOW | Magic numbers e `print`/`debug=True` fixo | `routes/task_routes.py:96-114`, `app.py:34` | Regra invisível; debugger exposto |

---

## Construção da Skill

### Design

A skill segue a convenção do Claude Code: `.claude/skills/refactor-arch/`
com `SKILL.md` (frontmatter `name`/`description` com gatilhos de uso +
procedimento em 3 fases) e `references/` em Markdown com o conhecimento de
domínio:

| Arquivo | Papel |
|---|---|
| `SKILL.md` | Orquestra as 3 fases: Análise → Auditoria (com pausa de confirmação) → Refatoração MVC + validação |
| `references/project-analysis.md` | Heurísticas para detectar linguagem, framework, banco, domínio e arquitetura |
| `references/anti-patterns-catalog.md` | 20 anti-patterns com severidade, sinais de detecção e impacto, incluindo tabela de APIs deprecated → equivalente moderno |
| `references/report-template.md` | Formato obrigatório do relatório (resumo por severidade, findings CRITICAL→LOW, validação) |
| `references/mvc-guidelines.md` | Responsabilidades de Config/Models/Controllers/Views/Middlewares e regras de dependência |
| `references/refactoring-playbook.md` | 14 transformações concretas antes/depois, uma por anti-pattern |

Decisões centrais:

- **Fase 2 pausa obrigatoriamente** e pede confirmação antes de tocar em
  qualquer arquivo — o humano revisa o relatório antes da refatoração.
- **Finding só com evidência**: arquivo e linha do código original; segredo
  encontrado é citado pelo nome da variável, nunca pelo valor.
- **Comportamento preservado por padrão**; mudança só quando o comportamento
  é falha de segurança, e documentada (ex.: `/admin/*` gated, senha fora da
  resposta).
- **Validação real é parte da Fase 3**: subir a aplicação e exercitar os
  endpoints originais, registrando comandos e respostas.

### Anti-patterns escolhidos e por quê

O catálogo cobre os problemas que os 3 projetos realmente exibem, agrupados
pela escala do enunciado: CRITICAL (God Class, credenciais hardcoded, SQL
injection, endpoint admin destrutivo, exposição de dado sensível), HIGH
(criptografia fraca, fat controller, estado global, callback hell, falta de
integridade), MEDIUM (N+1, APIs deprecated, validação ausente, erro genérico,
duplicação, listagem ilimitada) e LOW (magic numbers, nomenclatura, código
morto, logging improvisado). São 20 itens — acima do mínimo de 8 — porque os
projetos combinam falhas de segurança, arquitetura e qualidade, e a skill
precisa reconhecer as três famílias em qualquer stack.

### Como o agnosticismo foi garantido

- Nenhum nome de projeto, tabela, rota ou domínio aparece na skill; os
  exemplos são genéricos ou pseudocódigo adaptável.
- A Fase 1 **detecta** a stack por manifestos e sinais de código em vez de
  assumi-la; o catálogo descreve **sinais** (ex.: "query dentro de loop",
  "literal atribuído a `SECRET`/`API_KEY`") que existem em qualquer linguagem.
- A tabela de APIs deprecated cobre Python/Flask/SQLAlchemy e Node/Express,
  e o playbook mostra a transformação, não a sintaxe de um projeto.
- Prova prática: a mesma cópia da skill foi aplicada a Flask monolítico,
  Express com God Class e Flask com camadas parciais, gerando relatórios e
  refatorações coerentes nos três.

### Desafios encontrados e soluções

- **Preservar contrato × corrigir segurança**: endpoints como `/admin/query`
  e o campo `senha` nas respostas são comportamento original, mas inseguros.
  Solução: manter a rota atrás de flag+token e remover o campo sensível,
  documentando cada mudança no relatório.
- **Senha legada**: trocar MD5/texto puro por hash moderno invalida bancos
  antigos. Solução: seed e cadastro já nascem com hash; a limitação está
  documentada nos relatórios/README dos projetos.
- **Projeto já parcialmente organizado** (task-manager): em vez de reescrever,
  a refatoração move responsabilidades (regra da rota → controller, query →
  agregação/model) e completa o que faltava (config, error handler, token
  assinado).
- **Callback hell sem trocar o driver**: wrapper Promise fino sobre o
  `sqlite3` permitiu controllers `async/await` sem nova dependência.

---

## Resultados

### Resumo dos relatórios

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total |
|---|---|---|---|---|---|
| 1 — code-smells-project | 4 | 3 | 3 | 2 | 12 |
| 2 — ecommerce-api-legacy | 2 | 4 | 3 | 2 | 11 |
| 3 — task-manager-api | 2 | 3 | 4 | 3 | 12 |

Relatórios completos: [`reports/audit-project-1.md`](reports/audit-project-1.md),
[`reports/audit-project-2.md`](reports/audit-project-2.md),
[`reports/audit-project-3.md`](reports/audit-project-3.md).

### Antes/depois estrutural

**Projeto 1** — antes: `app.py` + `controllers.py` + `models.py` +
`database.py` misturando tudo. Depois:

```text
code-smells-project/
├── app.py                        # entry point (composition root)
├── .env.example
└── src/
    ├── config/settings.py
    ├── database.py
    ├── models/                   # produto, usuário, pedido
    ├── controllers/              # produto, usuário, pedido, sistema
    ├── views/routes.py
    └── middlewares/error_handler.py
```

**Projeto 2** — antes: `src/app.js` + `src/AppManager.js` (God Class) +
`src/utils.js` (segredos/cache). Depois:

```text
ecommerce-api-legacy/src/
├── app.js                        # entry point (composition root)
├── config.js
├── database.js                   # SQLite com Promise + schema/seed
├── models/                       # user, course, enrollment, report
├── controllers/                  # checkout, report, user
├── views/routes.js
├── middlewares/errorHandler.js
└── utils/password.js             # scrypt
```

**Projeto 3** — antes: `models/`, `routes/` gordas, `services/`, `utils/`,
config hardcoded no `app.py`. Depois:

```text
task-manager-api/
├── app.py                        # entry point (composition root)
├── config/settings.py
├── database.py
├── models/                       # user, task, category
├── controllers/                  # task, user, report/category
├── views/                        # blueprints finos
├── middlewares/error_handler.py
├── services/notification_service.py
└── utils/helpers.py              # constantes e validação únicas
```

### Checklist de validação

#### Projeto 1 — code-smells-project

- [x] Fase 1 detecta Python/Flask, domínio e-commerce, 4 arquivos
- [x] Fase 2: 12 findings ordenados CRITICAL→LOW com arquivo/linha
- [x] Fase 2 pausa e pede confirmação antes da Fase 3 (procedimento da skill)
- [x] Fase 3: estrutura MVC, config por ambiente, models parametrizados, views finas, controllers com fluxo, error handler centralizado, entry point claro
- [x] Aplicação sobe sem erros e endpoints originais respondem (logs abaixo)

#### Projeto 2 — ecommerce-api-legacy

- [x] Fase 1 detecta Node/Express, domínio LMS/checkout, 3 arquivos
- [x] Fase 2: 11 findings ordenados CRITICAL→LOW com arquivo/linha
- [x] Fase 2 pausa e pede confirmação antes da Fase 3 (procedimento da skill)
- [x] Fase 3: estrutura MVC, config por ambiente, models async, controllers com fluxo, views finas, error handler centralizado, entry point claro
- [x] Aplicação sobe sem erros e endpoints originais respondem (logs abaixo)

#### Projeto 3 — task-manager-api

- [x] Fase 1 detecta Python/Flask + SQLAlchemy, domínio task manager, camadas parciais
- [x] Fase 2: 12 findings ordenados CRITICAL→LOW, incluindo APIs deprecated
- [x] Fase 2 pausa e pede confirmação antes da Fase 3 (procedimento da skill)
- [x] Fase 3: estrutura MVC completada sem quebrar contratos, config por ambiente, error handler centralizado, entry point claro
- [x] Aplicação sobe sem erros e endpoints originais respondem (logs abaixo)

### Logs de validação (execução real)

Projeto 1 (`PORT=5001 DATABASE_PATH=/tmp/loja-test.db .venv/bin/python app.py`):

```text
GET / → 200 | GET /health → 200 (sem secret/db_path/debug)
GET /produtos → 200 (10 seed) | GET /produtos/busca?q=mouse → 200 (1 item)
POST /produtos → 201 | PUT /produtos/11 → 200 | DELETE /produtos/11 → 200
GET /usuarios → 200 (sem senha) | POST /usuarios → 201
POST /login → 200 | POST /login com SQL injection → 401
POST /pedidos → 201 (total 299.8) | GET /pedidos/usuario/2 → 200 com itens
PUT /pedidos/1/status → 200 | GET /relatorios/vendas → 200
POST /admin/query → 403 | POST /admin/reset-db → 403 (gated por padrão)
```

Projeto 2 (`PORT=3001 node src/app.js`):

```text
LMS API rodando na porta 3001...
POST /api/checkout (4111...) → 200 {"msg":"Sucesso","enrollment_id":2}
POST /api/checkout (5111...) → 400 Pagamento recusado
POST /api/checkout (curso 999) → 404 Curso não encontrado
GET /api/admin/financial-report → 200 (receita 997 e 497 por curso)
DELETE /api/users/1 → 200 (relatório seguinte sem órfãos)
```

Projeto 3 (`seed.py` + `PORT=5002 .venv/bin/python app.py`):

```text
Seed concluído com sucesso! 3 usuários, 4 categorias, 10 tasks
GET /tasks → 200 | GET /tasks/stats → 200 | GET /tasks/search?q=login → 200
POST /tasks → 201 | PUT /tasks/11 → 200 | DELETE /tasks/11 → 200
GET /users → 200 (sem senha) | POST /users → 201 | PUT /users/4 → 200
POST /login → 200 com token assinado
GET /categories → 200 | POST /categories → 201 | DELETE /categories/5 → 200
GET /reports/summary → 200 | GET /reports/user/1 → 200
```

### Observações por stack

- No Flask monolítico, a maior parte do trabalho foi **criar** as camadas e
  parametrizar SQL; no Express, foi **desmontar a God Class** e trocar
  callbacks por `async/await`; no Flask com camadas parciais, foi **mover
  responsabilidades** e corrigir segurança/qualidade sem reescrever.
- Os mesmos sinais do catálogo (segredo literal, query em loop, handler
  gordo, hash fraco) apareceram nas três stacks — é isso que torna a skill
  reutilizável.

---

## Como Executar

### Pré-requisitos

- Claude Code instalado e configurado (ferramenta usada neste desafio).
- Python 3.10+ (projetos 1 e 3) e Node.js 18+ (projeto 2).

### Executar a skill em cada projeto

```bash
# Projeto 1
cd code-smells-project
claude "/refactor-arch"

# Projeto 2
cd ../ecommerce-api-legacy
claude "/refactor-arch"

# Projeto 3
cd ../task-manager-api
claude "/refactor-arch"
```

A Fase 2 apresenta o relatório e **pausa pedindo confirmação** antes de
qualquer modificação; responda `y` para executar a Fase 3.

### Rodar e validar cada aplicação refatorada

```bash
# Projeto 1 — http://localhost:5000
cd code-smells-project
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py
curl http://localhost:5000/health
curl http://localhost:5000/produtos

# Projeto 2 — http://localhost:3000 (requisições de exemplo em api.http)
cd ../ecommerce-api-legacy
npm install
npm start
curl http://localhost:3000/api/admin/financial-report

# Projeto 3 — http://localhost:5000
cd ../task-manager-api
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python seed.py
python app.py
curl http://localhost:5000/tasks
curl http://localhost:5000/reports/summary
```

Configuração por ambiente de cada projeto: `.env.example` na raiz de cada
um (defaults apenas de desenvolvimento).

### Ordem sugerida

1. Análise manual (seção acima) para entender os problemas.
2. Criação da skill em `code-smells-project/.claude/skills/refactor-arch/`.
3. Execução no projeto 1, cópia da skill para os projetos 2 e 3 e execução
   em cada um, salvando os relatórios em `reports/`.
4. Validação de boot/endpoints de cada projeto refatorado.
