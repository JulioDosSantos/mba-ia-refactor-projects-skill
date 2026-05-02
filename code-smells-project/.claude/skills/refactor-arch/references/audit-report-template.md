# Template do Relatório de Auditoria — Fase 2

A Fase 2 produz **um arquivo Markdown** salvo em `reports/audit-project-<N>.md` e também imprime o conteúdo no terminal. O formato abaixo é obrigatório — ele garante consistência entre execuções e legibilidade tanto no terminal quanto no GitHub.

## Estrutura completa (copiar e preencher)

````markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome-do-projeto>
Stack:   <linguagem> + <framework>
Files:   <N> analyzed | ~<LOC> lines of code
Date:    <YYYY-MM-DD>

## Summary
CRITICAL: <X> | HIGH: <Y> | MEDIUM: <Z> | LOW: <W>

## Findings

[CRITICAL] <Nome do anti-pattern>
File: <path/relativo>:<linha-inicial>-<linha-final>
Description: <1-2 linhas descrevendo a ocorrência específica neste código>
Impact: <consequência prática se não corrigido>
Recommendation: <ação curta — pode referenciar §N do playbook>

[CRITICAL] <Nome do anti-pattern>
File: ...
...

[HIGH] <Nome do anti-pattern>
File: ...
...

[MEDIUM] <Nome do anti-pattern>
File: ...
...

[LOW] <Nome do anti-pattern>
File: ...
...

================================
Total: <N> findings
================================
````

## Regras de preenchimento

### Cabeçalho
- `Project`: nome do diretório-raiz do projeto.
- `Stack`: o que veio da Fase 1 (ex.: `Python + Flask 3.1.1`, `Node.js + Express 4.18`).
- `Files`: número de arquivos analisados (mesmo critério da Fase 1) e estimativa de LOC (linhas de código, ignore arquivos vazios).
- `Date`: data da execução, formato ISO `YYYY-MM-DD`.

### Summary
- **Conte os findings reais.** Se há 0 de uma severidade, escreva `0` — não omita a linha.
- A soma das contagens deve bater com o total no rodapé.

### Findings
- **Ordem**: `CRITICAL` → `HIGH` → `MEDIUM` → `LOW`. Dentro da mesma severidade, ordene por arquivo (alfabético) e depois por linha inicial.
- **Severidade entre colchetes maiúsculos**: `[CRITICAL]`, `[HIGH]`, `[MEDIUM]`, `[LOW]`. Usado por humanos e ferramentas para filtrar.
- **`File:` é obrigatório e específico**:
  - Para uma única linha: `app.py:8`.
  - Para um bloco: `models.py:1-350`.
  - Para múltiplas ocorrências do mesmo anti-pattern no mesmo arquivo: liste cada uma como finding separado, **não** agrupe (`app.py:8, 12, 19` é proibido — o leitor perde a localização exata de cada caso).
- **`Description`**: descreva o que foi encontrado **neste código**, não a teoria do anti-pattern. Mau: "God class é quando uma classe faz muita coisa". Bom: "Arquivo `models.py` (350 linhas) define produto, usuário, pedido e item-pedido, com queries SQL inline e lógica de validação misturada".
- **`Impact`**: consequência prática (testabilidade, segurança, performance, manutenibilidade) — não repita a teoria.
- **`Recommendation`**: ação curta. Pode referenciar uma seção do playbook (`Ver Playbook §1`) — isso evita duplicar conteúdo.

### Total
- `Total: <N> findings` no rodapé com a régua `=`. `<N>` = soma das severidades do Summary.

## Quando o relatório é "bom"

Use estes critérios antes de imprimir:

- ✅ Cada finding tem `arquivo:linha(s)` específico.
- ✅ Findings ordenados por severidade.
- ✅ Pelo menos 5 findings.
- ✅ Pelo menos 1 finding `CRITICAL` ou `HIGH`.
- ✅ Se o catálogo lista "Deprecated APIs" e o projeto tem uma API deprecada de fato, ela aparece (ou está justificada a ausência).
- ✅ Summary bate com o total.
- ✅ Sem teoria genérica — cada finding ancora num trecho concreto.

## Exemplo curto (referência visual)

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~800 lines of code
Date:    2026-05-02

## Summary
CRITICAL: 4 | HIGH: 5 | MEDIUM: 2 | LOW: 3

## Findings

[CRITICAL] God Class / God Module
File: models.py:1-350
Description: Arquivo único contém modelo, queries SQL, validação e
             formatação para 4 domínios (produtos, usuários, pedidos, itens).
Impact: Impossível testar em isolamento; mudança em qualquer domínio impacta os outros.
Recommendation: Separar em arquivos por domínio (ver Playbook §1).

[CRITICAL] Hardcoded Credentials
File: app.py:8
Description: SECRET_KEY definida como string literal 'minha-chave-super-secreta-123'.
Impact: Credencial vaza em commits; impossível rotacionar sem mudar código.
Recommendation: Mover para variável de ambiente (ver Playbook §2).

...

================================
Total: 14 findings
================================
```

## Saída no terminal vs arquivo

- O **arquivo** `reports/audit-project-<N>.md` deve conter exatamente este formato.
- A **saída do terminal** pode ser idêntica ao arquivo (preferível) ou condensada se for muito grande — mas, neste caso, sempre informe ao usuário o caminho do arquivo completo.
