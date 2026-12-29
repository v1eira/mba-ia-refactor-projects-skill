# Guidelines MVC — Arquitetura-Alvo (Fase 3)

## Princípio

Separar **o que a aplicação guarda** (Model), **o que ela decide** (Controller)
e **como ela é acessada** (View/Routes), com configuração e preocupações
transversais fora das três camadas. O fluxo de uma requisição é sempre:

```text
View/Route → Controller → Model → banco
                  ↑
        config / middlewares (transversais)
```

Nenhuma camada pula outra: rota não fala com banco; model não conhece HTTP;
controller não monta SQL nem serializa resposta campo a campo sem necessidade.

## Camadas e responsabilidades

### Config (`config/`)
- Único lugar que lê variáveis de ambiente.
- Segredos só via ambiente; defaults apenas de desenvolvimento, documentados
  (ex.: `SECRET_KEY` com default `dev-only-change-me` e aviso no README).
- Expõe um objeto/estrutura de configuração imutável para o resto da aplicação.
- Nada de config espalhada: porta, host, caminho do banco, debug, CORS e
  credenciais de serviços externos moram aqui.

### Models (`models/`)
- Um módulo por entidade/agregado (produto, usuário, pedido...).
- Encapsula **todo** o acesso a dados: queries parametrizadas ou ORM, nunca
  concatenação de entrada em SQL.
- Expõe operações com nome de domínio (`listar`, `buscar_por_id`, `criar`),
  retornando dados puros (dict/objeto), sem objetos de request/response.
- Não expõe campos sensíveis na serialização (senha nunca sai do model).
- Operações multi-tabela acontecem em transação, com rollback em falha.
- Consultas de lista usam JOIN/agregação/eager loading — nada de N+1.

### Controllers (`controllers/`)
- Concentra o **fluxo da aplicação**: lê a entrada já parseada, valida,
  aplica regras de negócio, chama models/serviços e decide status/resposta.
- Validação de entrada consistente (mesma regra no create e no update),
  reaproveitando constantes/helpers compartilhados.
- Efeitos colaterais (e-mail, notificação, auditoria) via serviço/logger
  dedicado, nunca `print` disfarçado de integração.
- Não conhece detalhes de SQL nem monta query.

### Views / Routes (`views/` ou `routes/`)
- Apenas declara método + caminho e liga ao controller correspondente
  (blueprint/router por recurso).
- Handler de rota é uma linha de delegação; nenhuma regra, query ou validação
  mora aqui.
- Agrupa rotas por recurso; prefixos e nomes consistentes.

### Middlewares (`middlewares/`)
- **Error handling centralizado**: um único lugar traduz exceções em resposta
  HTTP (status + corpo padronizado), sem vazar mensagem interna/stack.
- Outras preocupações transversais quando existirem: CORS, logging de
  requisição, autenticação/autorização, rate limiting.

### Entry point (composition root)
- Um único arquivo claro (`app.py`, `src/app.js`, `main.*`) que: carrega
  config, inicializa banco, registra rotas/middlewares e sobe o servidor.
- Sem regra de negócio e sem rotas definidas inline nele.
- Deve ser importável sem efeito colateral de subir servidor (guard
  `if __name__ == "__main__"` / `require.main === module`), para testes e seeds.

## Estrutura-alvo genérica

Adapte nomes/extensões à stack, mantendo as camadas reconhecíveis:

```text
<projeto>/
├── app.py | src/app.js          # entry point (composition root)
├── config/                      # configuração via ambiente
│   └── settings.*
├── models/                      # um módulo por entidade
│   ├── <entidade>_model.*
│   └── ...
├── controllers/                 # fluxo e regras de negócio
│   ├── <recurso>_controller.*
│   └── ...
├── views/ (ou routes/)          # só declaração de rotas
│   └── <recurso>_routes.*
├── middlewares/
│   └── error_handler.*
├── .env.example                 # variáveis esperadas, sem segredos reais
└── README.md
```

Projetos que já têm camadas parciais não precisam ser reescritos do zero:
mova responsabilidades para a camada certa (regra que estava na rota vai para
o controller; query que estava no controller vai para o model) e complete o
que falta (config, error handler, entry point limpo).

## Regras de dependência

| Camada | Pode depender de | Nunca depende de |
|---|---|---|
| Views/Routes | Controllers | Models, banco, config de segredo |
| Controllers | Models, serviços, config | SQL cru, objetos de rota |
| Models | Banco/ORM, config de conexão | HTTP (request/response), controllers |
| Middlewares | Config, logger | Regra de negócio |
| Entry point | Todas (montagem) | — |

## Checklist de conformidade

- [ ] Configuração extraída, sem segredo hardcoded
- [ ] Models abstraem todos os dados, queries parametrizadas
- [ ] Views/Routes separadas e finas
- [ ] Controllers concentram o fluxo e as regras
- [ ] Error handling centralizado, sem vazar erro interno
- [ ] Entry point claro e importável
- [ ] Endpoints e contratos originais preservados
- [ ] Aplicação sobe e endpoints respondem (validação real registrada)
