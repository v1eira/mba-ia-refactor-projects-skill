# Catálogo de Anti-Patterns (Fase 2)

Para cada anti-pattern: **severidade padrão**, **sinais de detecção** (o que
procurar no código) e **impacto**. Severidade pode subir um nível quando o
contexto agrava (ex.: o mesmo problema exposto publicamente sem autenticação).

## Escala de severidade

- **CRITICAL** — falha grave de segurança ou arquitetura: expõe dados/segredos,
  permite injeção, ou mistura todas as responsabilidades num lugar só.
- **HIGH** — violação forte de MVC/SOLID que dificulta manutenção e testes:
  regra de negócio presa em rota/controller, acoplamento sem injeção, estado
  global mutável, criptografia fraca.
- **MEDIUM** — padronização, duplicação, performance moderada: N+1, validação
  ausente, APIs deprecated, tratamento de erro genérico.
- **LOW** — legibilidade: nomenclatura ruim, magic numbers, imports mortos,
  logs com `print`/`console.log` espalhados.

---

## CRITICAL

### 1. God Class / God Module
Um arquivo/classe concentra roteamento, regra de negócio, SQL e formatação de
vários domínios.
- **Sinais:** arquivo > 300 linhas com funções de domínios diferentes; classe
  com métodos de persistência + HTTP + pagamento + relatório; nome genérico
  (`Manager`, `Utils`, `AppManager`, `helpers` gigante).
- **Impacto:** impossível testar em isolamento; qualquer mudança afeta tudo.

### 2. Credenciais e segredos hardcoded
Senhas, chaves de API, `SECRET_KEY`, tokens de gateway escritos no código.
- **Sinais:** literais atribuídos a nomes como `SECRET`, `PASSWORD`, `API_KEY`,
  `TOKEN`, `dbPass`, `paymentGatewayKey`; strings de conexão com senha;
  segredo repetido em mais de um arquivo.
- **Impacto:** segredo vaza com o repositório; rotação exige deploy de código.

### 3. SQL Injection (query montada por concatenação)
SQL construído concatenando/interpolando entrada do usuário.
- **Sinais:** `"SELECT ... " + variavel`, f-strings/template literals dentro de
  `execute`/`query`, `LIKE '%" + termo + "%'`. Contraste: placeholders
  (`?`, `%s`) com parâmetros separados são o padrão correto.
- **Impacto:** leitura/escrita arbitrária no banco, bypass de autenticação.

### 4. Endpoint administrativo destrutivo sem autenticação
Rota pública que apaga dados, reseta o banco ou executa SQL arbitrário.
- **Sinais:** handlers `/admin/*` sem checagem de auth/token executando
  `DELETE`/`DROP`/query recebida no body.
- **Impacto:** qualquer pessoa na rede destrói ou exfiltra o banco.

### 5. Exposição de dados sensíveis na resposta
Senha (mesmo hasheada), secret, caminho interno ou debug retornados pela API.
- **Sinais:** `to_dict`/serialização incluindo campo `password`/`senha`;
  endpoint de health/status retornando config; listagem de usuários com senha.
- **Impacto:** vazamento direto de credenciais e informações internas.

## HIGH

### 6. Criptografia de senha fraca ou caseira
MD5/SHA1 sem salt, base64 "disfarçado", algoritmo inventado, senha em texto puro.
- **Sinais:** `hashlib.md5`, `createHash('md5')`, funções tipo `badCrypto`,
  comparação direta de senha com coluna em texto puro, seed com senha legível
  gravada sem hash.
- **Impacto:** senhas quebráveis em segundos se o banco vazar.

### 7. Fat Controller / lógica de negócio na rota
Handler HTTP com validação detalhada, regras, queries e efeitos colaterais
(e-mail, notificação) inline.
- **Sinais:** função de rota > 60 linhas; SQL/ORM direto no handler; regras
  como cálculo de desconto/total dentro da rota; `print` de "enviando e-mail".
- **Impacto:** regra não reutilizável nem testável sem subir HTTP.

### 8. Estado global mutável compartilhado
Conexão única global, cache global, contadores globais acessados por todos.
- **Sinais:** variável de módulo reatribuída com `global`, objeto `cache = {}`
  exportado e mutado em vários lugares, singleton de banco sem ciclo de vida.
- **Impacto:** concorrência insegura, testes interferindo entre si, vazamento
  de memória.

### 9. Callback Hell / pirâmide de callbacks
Fluxo assíncrono aninhado em 3+ níveis de callbacks (comum em Node legado).
- **Sinais:** indentação crescente de `(err, result) => { ... }`, variável
  `self = this` para contornar escopo, contadores manuais de "pending".
- **Impacto:** fluxo ilegível, tratamento de erro inconsistente, bugs de ordem.

### 10. Falta de integridade referencial nas operações
Delete que deixa órfãos, operações multi-tabela sem transação.
- **Sinais:** `DELETE` de entidade-pai sem tratar filhos; inserts sequenciais
  dependentes sem `BEGIN/COMMIT`/rollback; comentário admitindo dado "sujo".
- **Impacto:** banco inconsistente, relatórios errados, erros futuros.

## MEDIUM

### 11. Queries N+1
Uma query por item dentro de loop, em vez de JOIN/eager loading/agregação.
- **Sinais:** `execute`/`query.get`/`findOne` dentro de `for`/`forEach` sobre
  resultado de outra query; contadores calculados carregando tudo em memória.
- **Impacto:** latência e carga no banco crescem linearmente com os dados.

### 12. APIs deprecated
Uso de APIs obsoletas da linguagem/framework/ORM. Sempre recomende o
equivalente moderno:

| Deprecated | Equivalente moderno |
|---|---|
| `datetime.utcnow()` (Python ≥ 3.12) | `datetime.now(timezone.utc)` |
| `Model.query.get(id)` (Flask-SQLAlchemy/SQLAlchemy 2) | `db.session.get(Model, id)` |
| `Query.get_or_404` legado / `session.query(...)` estilo 1.x | `db.get_or_404(...)` / `db.session.execute(db.select(...))` |
| `@app.before_first_request` (Flask ≥ 2.3 removido) | inicialização explícita no composition root |
| `flask.escape`, `flask.Markup` (Flask ≥ 2.3) | `markupsafe.escape`, `markupsafe.Markup` |
| `body-parser` separado (Express ≥ 4.16) | `express.json()` / `express.urlencoded()` |
| `new Buffer(...)` (Node) | `Buffer.from(...)` / `Buffer.alloc(...)` |
| `crypto.createCipher` (Node, removido) | `crypto.createCipheriv` com IV aleatório |
| callbacks de `fs`/`sqlite3` sem promisify onde há alternativa | `fs.promises`, wrapper `async/await` sobre o driver |
| `hashlib.md5` para senha | `werkzeug.security.generate_password_hash` / `crypto.scrypt` / bcrypt / argon2 |
| `request.get_json()` sem `silent`/validação quando o body pode não ser JSON | validar presença/tipo e responder 400 |

- **Sinais:** os padrões da coluna esquerda; warnings de deprecação no boot.
- **Impacto:** quebra em upgrade, comportamento removido, risco de segurança.

### 13. Validação de entrada ausente ou inconsistente
Campos aceitos sem tipo/faixa/formato, validação duplicada e divergente entre
rotas, helpers de validação existentes mas não usados.
- **Sinais:** `data.get(...)` direto para o banco; mesma regra reescrita em
  create/update com mensagens diferentes; constantes de validação definidas e
  ignoradas.
- **Impacto:** dados inválidos persistem; comportamento imprevisível.

### 14. Tratamento de erro genérico ou vazante
`except:` pelado, `catch` que engole o erro, stack/mensagem interna na resposta.
- **Sinais:** `except:` sem tipo, `return jsonify({'erro': str(e)}), 500`,
  ausência de rollback após falha de escrita, status HTTP inconsistente.
- **Impacto:** bugs silenciosos e vazamento de detalhes internos.

### 15. Duplicação de código (serialização/regras repetidas)
Mesmo bloco de montagem de dict/JSON ou regra copiado em várias funções.
- **Sinais:** `to_dict` manual repetido campo a campo em list/get; cálculo de
  "overdue"/percentual copiado; bloco de validação idêntico em 2+ rotas.
- **Impacto:** correção precisa ser feita em N lugares; divergência inevitável.

### 16. Ausência de paginação / listagem ilimitada
Endpoint de lista retorna a tabela inteira.
- **Sinais:** `SELECT *`/`query.all()` sem `LIMIT` em rota de listagem.
- **Impacto:** payload e memória sem teto conforme os dados crescem.

## LOW

### 17. Magic numbers e strings mágicas
Limites, taxas e status literais espalhados sem constante nomeada.
- **Sinais:** `if faturamento > 10000`, `len(nome) > 200`, status como string
  solta repetida, porta/host literais fora da config.
- **Impacto:** regra de negócio invisível e difícil de ajustar.

### 18. Nomenclatura ruim e nomes crípticos
Variáveis de uma letra ou abreviadas sem necessidade (`u`, `e`, `cid`, `cc`).
- **Sinais:** parâmetros de request renomeados para siglas; funções com nome
  que não diz o que fazem.
- **Impacto:** leitura lenta, erro de manutenção.

### 19. Código morto e imports não utilizados
Imports, variáveis e funções que ninguém usa; dependências declaradas e não usadas.
- **Sinais:** `import os, sys, json` sem uso; variável atribuída e ignorada;
  pacote no manifesto sem nenhum import.
- **Impacto:** ruído, superfície de ataque e confusão sobre o que é real.

### 20. Logging improvisado
`print`/`console.log` como observabilidade, incluindo dados sensíveis no log.
- **Sinais:** `print("ERRO: " + str(e))`, `console.log` com cartão/chave/e-mail,
  ausência de níveis (info/warn/error) e de logger configurável.
- **Impacto:** sem rastreabilidade; risco de vazar segredo em log.
