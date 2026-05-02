---
name: refactor-arch
description: Auditoria arquitetural e refatoração para o padrão MVC, agnóstica de tecnologia. Use sempre que o usuário invocar `/refactor-arch`, ou quando pedir para "auditar arquitetura", "refatorar para MVC", "encontrar code smells", "limpar projeto legado", "remover anti-patterns" ou "padronizar a estrutura" de um projeto — mesmo que não mencione MVC explicitamente. Funciona em Python, Node.js e qualquer stack: a Fase 1 detecta linguagem e framework antes de agir.
---

# refactor-arch — Auditoria e Refatoração Arquitetural

Esta skill executa **três fases sequenciais** sobre o projeto no diretório de trabalho atual:

1. **Fase 1 — Análise**: detecta stack, mapeia a arquitetura atual e imprime um resumo.
2. **Fase 2 — Auditoria**: cruza o código contra o catálogo de anti-patterns, gera um relatório estruturado e **pausa pedindo confirmação humana** antes de modificar qualquer arquivo.
3. **Fase 3 — Refatoração**: reestrutura o projeto para o padrão MVC e valida que a aplicação continua funcionando.

A skill é **agnóstica de tecnologia**. Nunca assuma a stack — detecte primeiro (Fase 1) e só então aplique heurísticas específicas. Os arquivos de referência cobrem Python e Node.js de forma explícita, mas as regras se generalizam para qualquer linguagem que siga MVC.

## Quando NÃO usar esta skill

- Mudanças pontuais (renomear variável, corrigir um bug isolado).
- Projetos já bem estruturados sem dívida arquitetural relevante (ainda assim, a Fase 1 pode confirmar isso).
- Quando o usuário pediu apenas leitura/explicação do código, sem refatoração.

## Princípios não-negociáveis

- **Pausa obrigatória entre Fase 2 e Fase 3.** Nunca modifique arquivos do projeto sem que o humano tenha aprovado o relatório explicitamente. Pré-criar pastas vazias da estrutura MVC também conta como modificação.
- **Severidades padronizadas**: `CRITICAL` > `HIGH` > `MEDIUM` > `LOW`. Use exatamente esses rótulos. Definições estão em `references/anti-patterns-catalog.md`.
- **Localização exata**: todo finding precisa ter `arquivo:linha` (ou `arquivo:linha-linha` para blocos). Sem isso o relatório é inacionável.
- **Validação real ao final**: a Fase 3 só está completa se a aplicação iniciar e os endpoints originais responderem. Não assuma sucesso.

## Arquivos de referência

Carregue cada referência conforme entra na fase correspondente — não tudo de uma vez.

| Arquivo | Quando carregar |
|---------|-----------------|
| `references/project-analysis.md` | Início da Fase 1 |
| `references/anti-patterns-catalog.md` | Início da Fase 2 |
| `references/audit-report-template.md` | Ao montar o relatório, ainda na Fase 2 |
| `references/mvc-architecture.md` | Início da Fase 3 (define a estrutura alvo) |
| `references/refactoring-playbook.md` | Durante a Fase 3 (transformações concretas) |

---

## Fase 1 — Análise

**Objetivo**: produzir um resumo factual do projeto. Não opinar, não auditar ainda.

**Passos**:

1. Liste arquivos relevantes do projeto (ignore `node_modules/`, `.venv/`, `__pycache__/`, `.git/`, `dist/`, `build/`).
2. Carregue `references/project-analysis.md` e aplique as heurísticas para detectar:
   - Linguagem dominante
   - Framework e versão (quando inferível dos manifestos)
   - Dependências relevantes
   - Banco de dados e tabelas/coleções
   - Domínio da aplicação (em uma frase, derivado de nomes de modelos/rotas)
   - Arquitetura atual (monolítica em poucos arquivos vs camadas parciais vs MVC completo)
3. Imprima exatamente este formato no terminal (mantenha as réguas `=`):

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <linguagem>
Framework:     <framework e versão>
Dependencies:  <lista curta>
Domain:        <descrição em 1 linha>
Architecture:  <descrição da arquitetura atual>
Source files:  <N> files analyzed
DB tables:     <lista>
================================
```

Se algum campo não for inferível, escreva `unknown` em vez de inventar.

---

## Fase 2 — Auditoria

**Objetivo**: produzir um relatório de findings confiável e pedir aprovação humana.

**Passos**:

1. Carregue `references/anti-patterns-catalog.md`. Para cada anti-pattern, aplique os sinais de detecção contra os arquivos da Fase 1.
2. Para cada ocorrência confirmada, registre: severidade, nome do anti-pattern, `arquivo:linha(s)`, descrição (1-2 linhas), impacto, recomendação.
3. Carregue `references/audit-report-template.md` e monte o relatório seguindo **exatamente** aquele template.
4. Ordene findings por severidade (`CRITICAL` → `HIGH` → `MEDIUM` → `LOW`). Empates: por arquivo, depois linha.
5. Salve o relatório em `reports/audit-project-<N>.md` na raiz do repositório (crie a pasta `reports/` se não existir). O `<N>` segue a ordem de execução do desafio: `1` = code-smells-project, `2` = ecommerce-api-legacy, `3` = task-manager-api. Se o nome do projeto não casar com nenhum desses, use `audit-<nome-do-projeto>.md`.
6. Imprima o relatório no terminal e, **ao final**, pergunte literalmente:

```
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

7. **Pare e aguarde resposta humana.** Só prossiga para a Fase 3 se o usuário responder `y` / `yes` / equivalente afirmativo. Qualquer outra resposta encerra a skill com o relatório salvo.

**Mínimo aceitável**: pelo menos 5 findings e ao menos 1 com severidade `CRITICAL` ou `HIGH`. Se o projeto for tão limpo que isso não se aplica, registre explicitamente no relatório que o critério mínimo não foi atingido em vez de inventar findings.

---

## Fase 3 — Refatoração

**Objetivo**: aplicar o padrão MVC, eliminando os findings da Fase 2, e validar.

**Passos**:

1. Carregue `references/mvc-architecture.md`. Essa é a estrutura-alvo (camadas, regras de cada uma, composition root).
2. Carregue `references/refactoring-playbook.md`. Para cada finding da Fase 2, escolha a transformação correspondente e aplique.
3. **Preserve o comportamento externo**: rotas, payloads, status codes e nomes de endpoint da API original devem continuar funcionando. Mudanças de URL/contrato exigem aviso explícito no relatório final.
4. Crie a nova estrutura conforme `mvc-architecture.md`. Em Python use `src/` ou raiz com pacotes; em Node.js use `src/`. Adapte ao idioma do projeto.
5. **Mova o código antigo, não duplique.** Se um arquivo legado (ex.: `controllers.py` na raiz, `AppManager.js`) foi inteiramente migrado para a nova estrutura, **remova-o**. Ter o código antigo e o novo coexistindo confunde a aplicação e gera imports ambíguos.
6. Atualize imports e o entry point para que a aplicação inicie a partir da nova estrutura.
7. **Validação obrigatória** (não pule):
   - Inicialize a aplicação no ambiente local (ex.: `python app.py`, `node src/app.js`, `flask run`, `npm start`). Confirme que ela sobe sem traceback/erro.
   - Faça uma chamada real (curl ou request HTTP) em pelo menos um endpoint não-trivial de cada controller migrado e verifique status code esperado.
   - Se houver suite de testes, rode-a.
8. Imprima o relatório final exatamente neste formato:

```
================================
PHASE 3: REFACTORING COMPLETE
================================
New Project Structure:
<árvore de diretórios resultante>

Validation
  ✓ Application boots without errors
  ✓ Endpoints respond correctly: <lista dos endpoints testados>
  ✓ Anti-patterns remaining: <0 ou lista do que sobrou e por quê>
================================
```

Se a validação falhar, **não declare sucesso**. Reporte o erro encontrado, o que foi tentado, e pare para que o humano decida.

---

## Memória de execução

Mantenha mentalmente a lista de findings da Fase 2 enquanto executa a Fase 3 — cada finding deve ser endereçado ou explicitamente justificado como "não corrigido nesta passada" no relatório final. Não silencie findings sem explicação.
