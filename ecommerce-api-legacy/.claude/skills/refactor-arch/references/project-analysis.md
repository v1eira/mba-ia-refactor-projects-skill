# Análise de Projeto — Heurísticas de Detecção (Fase 1)

Objetivo: descobrir linguagem, framework, banco, domínio e arquitetura atual
de um projeto desconhecido, sem assumir nada. Combine **manifestos** (fonte
mais confiável) com **sinais no código** (imports, extensões, vocabulário).

## 1. Inventário inicial

- Liste arquivos-fonte e conte linhas, ignorando: diretórios de dependências
  (`node_modules/`, `venv/`, `.venv/`, `vendor/`), build (`dist/`, `build/`,
  `target/`, `__pycache__/`), binários, arquivos de lock e a pasta da skill.
- Identifique o entry point: arquivo referenciado no manifesto (`main`,
  `scripts.start`), `if __name__ == "__main__"`, `app.listen(...)`,
  `create_app()`, `main()`.

## 2. Linguagem e versão

| Sinal | Linguagem provável |
|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, arquivos `.py` | Python |
| `package.json`, arquivos `.js`/`.ts` | Node.js (JavaScript/TypeScript) |
| `Gemfile`, arquivos `.rb` | Ruby |
| `composer.json`, arquivos `.php` | PHP |
| `pom.xml`, `build.gradle`, arquivos `.java`/`.kt` | Java/Kotlin |
| `go.mod`, arquivos `.go` | Go |
| `Cargo.toml`, arquivos `.rs` | Rust |
| `*.csproj`, arquivos `.cs` | C#/.NET |

Versão: campo `engines`/runtime no manifesto, pins de dependências, sintaxe
usada (ex.: f-strings e `match` indicam Python moderno; optional chaining
indica Node ≥ 14). Se não houver evidência, declare "versão não declarada".

## 3. Framework web

Procure imports/requires e padrões de rota:

| Sinal no código/manifesto | Framework |
|---|---|
| `from flask import`, `Flask(__name__)`, `@app.route`, `Blueprint` | Flask |
| `fastapi`, `APIRouter`, `@app.get` com type hints | FastAPI |
| `django`, `urlpatterns`, `INSTALLED_APPS` | Django |
| `require('express')`, `app.use`, `app.get/post`, `Router()` | Express |
| `@nestjs/*`, `@Controller()`, `@Module()` | NestJS |
| `rails`, `config/routes.rb`, `ActionController` | Ruby on Rails |
| `laravel`, `Route::get`, `artisan` | Laravel |
| `org.springframework`, `@RestController` | Spring |

Anote também bibliotecas transversais: ORM (SQLAlchemy, TypeORM, Prisma,
ActiveRecord), validação (marshmallow, pydantic, zod, joi), auth (JWT,
sessions), CORS, filas, e-mail.

## 4. Banco de dados e acesso a dados

- Strings de conexão e drivers: `sqlite3`, `psycopg`, `mysql`, `pg`,
  `mongoose`/MongoDB, `redis`.
- Estilo de acesso: SQL cru concatenado, SQL parametrizado (`?`, `%s`,
  placeholders nomeados), query builder, ORM com models declarativos.
- Schema: `CREATE TABLE` no código, migrations, models do ORM, seeds.
- Liste tabelas/entidades e relacionamentos (FKs, `relationship`, refs).

## 5. Domínio da aplicação

- Nomes de rotas, tabelas, classes e variáveis revelam o domínio
  (ex.: produtos/pedidos/usuários → e-commerce; cursos/matrículas/pagamentos
  → LMS; tasks/categorias → task manager).
- Resuma em uma frase com as entidades principais.
- Mapeie a **superfície de endpoints**: para cada rota, método + caminho +
  handler. Essa lista é o contrato que a Fase 3 deve preservar.

## 6. Arquitetura atual

Classifique com base em evidências, não em nomes de pastas:

- **Monolito sem camadas**: poucos arquivos grandes misturando rota, regra e SQL.
- **Camadas parciais**: existem pastas como `models/`, `routes/`, `services/`,
  mas as responsabilidades vazam entre elas (rota com regra e query, model
  formatando resposta HTTP, etc.).
- **MVC presente**: rotas finas, controllers orquestrando, models isolando dados.
- Sinais de alerta para a Fase 2: arquivos > 300 linhas, funções > 60 linhas,
  um único módulo importado por todos, estado global mutável, configuração
  espalhada/hardcoded.

## 7. Saída da fase

Imprima o resumo no formato definido no `SKILL.md` (PHASE 1) e guarde
internamente: lista de endpoints, lista de arquivos-fonte com contagem de
linhas e o comando de boot. Esses três itens alimentam a auditoria e a
validação final.
