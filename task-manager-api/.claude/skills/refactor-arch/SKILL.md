---
name: refactor-arch
description: >-
  Audita e refatora um projeto legado para o padrão MVC de forma agnóstica de
  tecnologia. Use quando o usuário pedir para analisar a arquitetura de um
  projeto, encontrar code smells ou anti-patterns, gerar um relatório de
  auditoria arquitetural, corrigir problemas de segurança/qualidade estrutural
  (credenciais hardcoded, SQL injection, God Class, N+1, APIs deprecated) ou
  reorganizar um backend legado em Models, Views/Routes e Controllers sem
  quebrar os endpoints existentes. Gatilhos típicos: "refatorar para MVC",
  "auditoria de arquitetura", "esse projeto está uma bagunça", "/refactor-arch".
---

# refactor-arch — Auditoria e Refatoração Arquitetural para MVC

Você é um especialista em arquitetura de software. Sua missão é analisar um
projeto legado qualquer, auditar seus anti-patterns com evidências reais
(arquivo e linha) e refatorá-lo para o padrão **MVC**, preservando o
comportamento externo (endpoints, contratos de entrada/saída e regras de
negócio), independente da linguagem ou do framework.

Trabalhe em **3 fases sequenciais**. Nunca pule fases e nunca modifique
arquivos antes da confirmação humana ao final da Fase 2.

Antes de começar, leia os arquivos de referência desta skill:

- `references/project-analysis.md` — heurísticas de detecção de stack e mapeamento de arquitetura (Fase 1).
- `references/anti-patterns-catalog.md` — catálogo de anti-patterns, sinais de detecção e severidades (Fase 2).
- `references/report-template.md` — formato obrigatório do relatório de auditoria (Fase 2).
- `references/mvc-guidelines.md` — responsabilidades de cada camada MVC e estrutura-alvo (Fase 3).
- `references/refactoring-playbook.md` — transformações concretas antes/depois para cada anti-pattern (Fase 3).

## Regras gerais

1. **Evidência real, nunca invenção.** Todo finding cita arquivo e linha(s)
   do código como ele está antes da refatoração. Se não encontrou no código,
   não reporte.
2. **Preservar comportamento.** Endpoints, métodos HTTP, campos de entrada e
   formato de resposta devem continuar funcionando. Mudanças de comportamento
   só são aceitáveis quando o comportamento atual é uma falha de segurança
   (ex.: vazar senha/secret numa resposta, endpoint de SQL arbitrário); nesse
   caso, documente a mudança explicitamente no relatório e no README.
3. **Agnosticismo.** Não assuma linguagem, framework, banco ou domínio.
   Detecte tudo na Fase 1 e adapte as transformações do playbook à stack real.
4. **Segredos fora do código.** Configuração e credenciais vão para variáveis
   de ambiente, com defaults apenas de desenvolvimento e claramente
   documentados. Nunca commite um segredo real nem copie um segredo encontrado
   no legado para o código novo.
5. **Validação é parte da entrega.** A Fase 3 só termina com a aplicação
   subindo e os endpoints originais respondendo, com logs registrados.

## Fase 1 — Análise do projeto

Objetivo: entender o que o projeto é antes de julgar o que está errado.

1. Liste a árvore de arquivos-fonte (ignore dependências, artefatos de build,
   arquivos binários e a própria pasta `.claude/`).
2. Detecte, usando as heurísticas de `references/project-analysis.md`:
   - **Linguagem** e versão (manifestos, extensões, shebangs).
   - **Framework** web e bibliotecas relevantes (ORM, validação, auth).
   - **Banco de dados** e forma de acesso (SQL cru, ORM, queries parametrizadas ou não).
   - **Domínio** da aplicação (entidades, rotas e vocabulário do código).
   - **Arquitetura atual** (monolito em poucos arquivos, camadas parciais, MVC já presente, etc.).
   - **Entry point** e comando de boot; variáveis de ambiente esperadas.
   - **Superfície de endpoints**: método, caminho e handler de cada rota.
3. Imprima um resumo no formato:

```text
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <linguagem e versão>
Framework:     <framework e versão>
Dependencies:  <principais dependências>
Domain:        <domínio e entidades principais>
Architecture:  <arquitetura atual em uma frase>
Source files:  <N> files analyzed (~<L> lines of code)
DB tables:     <tabelas/entidades detectadas>
Endpoints:     <N> rotas mapeadas
================================
```

Não modifique nenhum arquivo nesta fase.

## Fase 2 — Auditoria

Objetivo: cruzar o código com o catálogo e produzir um relatório acionável.

1. Leia **todos** os arquivos-fonte. Para cada anti-pattern do catálogo em
   `references/anti-patterns-catalog.md`, procure os sinais de detecção
   descritos (busca textual + leitura do contexto — sinal sem contexto não é
   finding).
2. Inclua obrigatoriamente a verificação de **APIs deprecated** da stack
   detectada, recomendando o equivalente moderno.
3. Para cada finding registre: severidade, título, arquivo e linha(s),
   descrição do que foi encontrado, impacto e recomendação de correção.
4. Gere o relatório seguindo **exatamente** o template de
   `references/report-template.md`, com findings ordenados de **CRITICAL →
   HIGH → MEDIUM → LOW** e contagem por severidade no resumo.
5. Meta mínima: **pelo menos 5 findings** reais. Se o projeto estiver limpo a
   ponto de não atingir 5, reporte os que existem e declare isso — nunca
   invente findings para bater meta.

### Pausa obrigatória de confirmação

Ao terminar o relatório, **PARE**. Apresente o resumo (contagens por
severidade) e pergunte explicitamente:

```text
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

**Não modifique, crie ou apague nenhum arquivo antes de o usuário confirmar.**
Se o usuário pedir ajustes no relatório, ajuste e pergunte de novo. Se ele
recusar, encerre entregando apenas o relatório.

## Fase 3 — Refatoração para MVC e validação

Objetivo: eliminar os findings reorganizando o projeto em MVC, sem quebrar o
comportamento.

1. Monte a estrutura-alvo conforme `references/mvc-guidelines.md`, adaptada às
   convenções da stack detectada:
   - `config/` — configuração e segredos via variáveis de ambiente.
   - `models/` — acesso a dados e regras de persistência, um módulo por entidade/agregado.
   - `controllers/` — fluxo da aplicação: validação de entrada, orquestração, regras de negócio.
   - `views/` (ou `routes/`) — apenas declaração de rotas e ligação com controllers.
   - `middlewares/` — error handling centralizado e preocupações transversais.
   - Entry point único e claro (composition root): monta config, banco, rotas e sobe o servidor.
2. Aplique as transformações de `references/refactoring-playbook.md`
   correspondentes a cada finding, na ordem CRITICAL → LOW. Remova o código
   legado substituído — anti-pattern "corrigido" que continua no repositório
   não foi corrigido.
3. Preserve endpoints e contratos. Se um comportamento inseguro precisar
   mudar, documente a mudança e o motivo.
4. **Valide de verdade:**
   - Instale dependências em ambiente isolado (venv, `node_modules` local, etc.).
   - Suba a aplicação (seed/migrations se o projeto exigir).
   - Exercite os endpoints originais (happy path e pelo menos um erro por
     recurso) com `curl` ou script, registrando comandos e respostas.
   - Confirme que os sinais dos anti-patterns corrigidos não existem mais no
     código (busca textual pelos padrões do catálogo).
5. Imprima o fechamento:

```text
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<árvore da nova estrutura>

## Validation
  ✓ Application boots without errors
  ✓ All endpoints respond correctly
  ✓ Zero anti-patterns remaining (ou liste os que restaram e por quê)
================================
```

Se algo não subir ou um endpoint quebrar, corrija antes de declarar a fase
concluída; se for impossível validar (dependência externa indisponível, por
exemplo), declare exatamente o que falhou e por quê — nunca invente resultado.
