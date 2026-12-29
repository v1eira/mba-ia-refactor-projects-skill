# Template do Relatório de Auditoria (Fase 2)

Use exatamente esta estrutura. Findings ordenados de **CRITICAL → HIGH →
MEDIUM → LOW**; dentro da mesma severidade, do maior impacto para o menor.
Arquivo e linhas referem-se ao código **original**, antes da refatoração.

```markdown
# Architecture Audit Report — <nome-do-projeto>

================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome-do-projeto>
Stack:   <linguagem> + <framework>
Files:   <N> analyzed | ~<L> lines of code
Domain:  <domínio e entidades>
Architecture (before): <arquitetura atual em uma frase>

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>
Total: <n> findings

## Findings

### [CRITICAL] <título do anti-pattern>
File: <arquivo>:<linha ou intervalo>
Description: <o que foi encontrado, com evidência concreta>
Impact: <consequência prática>
Recommendation: <correção aplicada ou proposta na Fase 3>

### [HIGH] <...>
...

## Validation (Phase 3 result)
- Boot: <comando usado e resultado real>
- Endpoints tested: <método caminho → status, um por linha>
- Anti-patterns remaining: <zero, ou lista justificada>
- Behavior changes: <nenhuma, ou mudanças de segurança documentadas>

================================
Total: <n> findings
================================
```

Regras de preenchimento:

1. **Um finding por problema**, mesmo que o mesmo anti-pattern apareça em
   vários arquivos — agrupe as ocorrências no campo `File` listando os
   principais locais, em vez de repetir o finding.
2. **Linhas exatas.** `models.py:28` ou `models.py:47-50`, nunca "em algum
   lugar do arquivo".
3. **Descrição factual.** Descreva o que o código faz; não copie segredos
   encontrados para o relatório (cite o nome da variável, não o valor).
4. **Recomendação acionável.** Diga a transformação concreta (ver playbook),
   não "melhorar a arquitetura".
5. A seção **Validation** é preenchida ao final da Fase 3 com resultados
   reais de boot e endpoints — nunca com resultados presumidos.
6. Se um finding não for corrigido na Fase 3, ele permanece no relatório com
   a justificativa na recomendação e entra em "Anti-patterns remaining".
