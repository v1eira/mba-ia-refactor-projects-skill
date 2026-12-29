# Playbook de Refatoração — Transformações Antes/Depois (Fase 3)

Cada transformação corresponde a um anti-pattern do catálogo. Exemplos em
pseudocódigo próximo de Python/JavaScript; adapte à stack real mantendo a
intenção. Aplique na ordem CRITICAL → LOW e valide o boot ao final de cada
grupo de mudanças.

## 1. Extrair configuração e segredos para o ambiente
**Corrige:** credenciais hardcoded, config espalhada.

Antes:
```python
app.config["SECRET_KEY"] = "<segredo-hardcoded>"
app.config["DEBUG"] = True
```
Depois (`config/settings.py` + `.env.example`):
```python
import os
class Settings:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
    DEBUG = os.environ.get("DEBUG", "false").lower() == "true"
    PORT = int(os.environ.get("PORT", "5000"))
```
Default só de desenvolvimento, documentado; produção injeta via ambiente.

## 2. Parametrizar queries (matar SQL injection)
**Corrige:** SQL por concatenação.

Antes:
```python
cursor.execute("SELECT * FROM usuarios WHERE email = '" + email + "'")
```
Depois:
```python
cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,))
```
Vale para `LIKE` também: `WHERE nome LIKE ?` com parâmetro `f"%{termo}%"`.

## 3. Quebrar God Class/Module por domínio e camada
**Corrige:** God Class, fat controller.

Antes: um arquivo com rotas + regras + SQL de produtos, usuários e pedidos.
Depois:
```text
models/produto_model.py      controllers/produto_controller.py
models/usuario_model.py      controllers/usuario_controller.py
models/pedido_model.py       controllers/pedido_controller.py
views/routes.py              # só liga rota → controller
```
Mova função a função, mantendo assinaturas e respostas; apague o arquivo
legado quando ele esvaziar.

## 4. Proteger/remover endpoint administrativo perigoso
**Corrige:** endpoint destrutivo sem autenticação, SQL arbitrário.

Antes: `POST /admin/query` executando o SQL do body para qualquer chamador.
Depois: endpoint removido **ou** atrás de flag + token de ambiente:
```python
if not settings.ENABLE_ADMIN_ENDPOINTS or request.headers.get("X-Admin-Token") != settings.ADMIN_TOKEN:
    return jsonify({"erro": "Não autorizado"}), 403
```
Documente a mudança de comportamento como correção de segurança.

## 5. Nunca serializar campo sensível
**Corrige:** exposição de senha/secret na resposta.

Antes:
```python
return {"id": u.id, "email": u.email, "senha": u.senha}
```
Depois: serialização explícita sem o campo sensível, definida num único lugar
(model ou serializer) e reutilizada por list/get/login.

## 6. Hash de senha moderno
**Corrige:** MD5/base64/caseiro/texto puro.

Antes:
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()
```
Depois:
```python
from werkzeug.security import generate_password_hash, check_password_hash
self.password = generate_password_hash(pwd)
# verificação: check_password_hash(self.password, pwd)
```
Em Node: `crypto.scrypt` com salt aleatório (ou bcrypt/argon2). Seeds passam
pelo mesmo `set_password`, nunca gravam texto puro.

## 7. Eliminar estado global mutável
**Corrige:** conexão/cache global.

Antes:
```python
db_connection = None
def get_db():
    global db_connection
    ...
```
Depois: uma classe/factory de banco criada no composition root e injetada nos
models; cache, se necessário, com escopo e invalidação explícitos — ou
removido quando era só enfeite.

## 8. Trocar callback hell por async/await com models promissificados
**Corrige:** pirâmide de callbacks (Node legado).

Antes:
```js
db.get(sql, [id], (err, course) => {
  db.get(sql2, [email], (err, user) => {
    db.run(sql3, [...], function (err) { /* ... */ });
  });
});
```
Depois:
```js
const course = await CourseModel.findActiveById(db, courseId);
const user = await UserModel.findOrCreate(db, { name, email, passwordHash });
const enrollment = await EnrollmentModel.create(db, user.id, course.id);
```
Wrapper fino sobre o driver (`get/all/run` retornando Promise) no módulo de
banco; controllers viram funções `async` lineares com `try/catch` central.

## 9. Matar N+1 com JOIN/agregação/eager loading
**Corrige:** query dentro de loop, contagem em memória.

Antes:
```python
for pedido in pedidos:
    itens = query("SELECT * FROM itens WHERE pedido_id = ?", pedido.id)
    for item in itens:
        nome = query("SELECT nome FROM produtos WHERE id = ?", item.produto_id)
```
Depois: uma query com `LEFT JOIN` pedidos→itens→produtos e montagem em
memória; contagens com `GROUP BY`; no ORM, `joinedload`/eager loading e
`db.session.get` em vez de `query.get` em loop.

## 10. Centralizar error handling e parar de vazar erro interno
**Corrige:** `except:` pelado, `str(e)` na resposta, rollback esquecido.

Antes:
```python
except Exception as e:
    return jsonify({"erro": str(e)}), 500
```
Depois (`middlewares/error_handler.py`):
```python
@app.errorhandler(Exception)
def handle_error(error):
    app.logger.exception("Unhandled error")
    return jsonify({"erro": "Erro interno"}), 500
```
Erros de domínio viram exceção própria com status/mensagem seguros; escrita
que falha faz rollback antes de propagar.

## 11. Validação única e compartilhada
**Corrige:** validação ausente/duplicada/divergente, constantes ignoradas.

Antes: regra de título/status/prioridade reescrita em create e update.
Depois: um validador por recurso usando as constantes compartilhadas
(`VALID_STATUSES`, limites nomeados), chamado pelos dois fluxos; entrada
inválida responde 400 com mensagem estável.

## 12. Transação e integridade em operações multi-tabela
**Corrige:** órfãos em delete, inserts dependentes sem transação.

Antes: deleta usuário e deixa matrículas/pagamentos; cria pedido, itens e
baixa estoque em commits separados.
Depois: uma transação por caso de uso (`BEGIN` → operações → `COMMIT`,
rollback em qualquer falha); delete trata filhos explicitamente (cascade ou
remoção ordenada) dentro da mesma transação.

## 13. Substituir APIs deprecated pelo equivalente moderno
**Corrige:** APIs deprecated do catálogo.

Exemplos: `datetime.utcnow()` → `datetime.now(timezone.utc)`;
`Model.query.get(id)` → `db.session.get(Model, id)`;
`body-parser` → `express.json()`; `new Buffer(x)` → `Buffer.from(x)`.
Faça a troca em todos os pontos e confirme que warnings de deprecação somem
do boot.

## 14. Nomear constantes e limpar ruído
**Corrige:** magic numbers, nomes crípticos, código morto, log improvisado.

Antes: `if total > 10000: desconto = total * 0.1`, variáveis `u/e/cid/cc`,
imports sem uso, `print("ERRO: ...")`.
Depois: constantes nomeadas (`DESCONTO_FAIXA_3 = 0.10`), nomes de domínio
(`user_name`, `course_id`), imports removidos e `logging`/`console` com nível
e sem dado sensível (nunca logar cartão, senha ou chave — no máximo mascarado).
