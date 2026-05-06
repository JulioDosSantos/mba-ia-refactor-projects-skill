# Skill de Auditoria e Refatoracao Arquitetural

Projeto do MBA de Engenharia de Software com IA — Desafio de Skills. Este repositorio contem uma Skill para Claude Code que automatiza a auditoria e refatoracao arquitetural de projetos legados para o padrao MVC, de forma agnostica de tecnologia.

**Ferramenta utilizada:** Claude Code
**Skill:** `/refactor-arch`
**Projetos-alvo:** 2 projetos Python/Flask + 1 projeto Node.js/Express

---

## A) Analise Manual

Antes de criar a skill, cada projeto foi analisado manualmente para identificar os anti-patterns que a skill precisaria detectar. Os achados abaixo serviram de input para o catalogo de anti-patterns.

### Projeto 1 — code-smells-project (Python/Flask)

**Stack**: Python 3 + Flask 3.1.1 + flask-cors + SQLite (`loja.db`)
**Arquitetura atual**: monolitica plana — 4 arquivos na raiz (`app.py`, `controllers.py`, `models.py`, `database.py`), totalizando ~800 linhas.
**Dominio**: API de E-commerce (produtos, pedidos, usuarios).

| # | Severidade | Anti-pattern | Localizacao | Por que e relevante |
|---|------------|--------------|-------------|---------------------|
| 1 | **CRITICAL** | Hardcoded Credentials | `app.py:7`, `controllers.py:289` | `SECRET_KEY = "minha-chave-super-secreta-123"` esta versionado em texto puro. Pior: a chave tambem e **retornada no payload do `/health`** (linha 289), entao qualquer cliente da API consegue le-la. |
| 2 | **CRITICAL** | SQL Injection | `models.py:28, 47-50, 58-60, 68, 92, 109-111, 127-128, 140, 148-150, 155, 158-160, 163-165, 174, 188, 192, 220, 224, 280, 289-297` | Praticamente **todas** as queries do projeto sao montadas via concatenacao de strings e f-strings com input de usuario. O endpoint `/login` (`models.py:109`) e o caso mais critico — autenticacao trivialmente burlavel. |
| 3 | **CRITICAL** | Endpoint de execucao de SQL arbitraria | `app.py:59-78` | A rota `POST /admin/query` aceita qualquer SQL no body e executa. Sem auth. E um RCE de banco completo. |
| 4 | **CRITICAL** | God Module | `controllers.py:1-293` e `models.py:1-315` | Um unico `controllers.py` com 13 handlers para 4 dominios (produtos, usuarios, pedidos, relatorios) e um unico `models.py` com queries + regras de negocio + formatacao. Impossivel testar isoladamente. |
| 5 | **HIGH** | Mutable Global State | `database.py:4` | `db_connection = None` global, mutado dentro de `get_db()`, com `check_same_thread=False`. Em ambientes multi-thread real, isso corrompe estado. |
| 6 | **HIGH** | Senhas em texto puro | `models.py:109-111`, `database.py:76-78` | Senhas armazenadas e comparadas sem hash. `admin@loja.com / admin123` literalmente em SQL. |
| 7 | **HIGH** | Business Logic em Controller | `models.py:235-273` e `controllers.py:42-55` | Calculo de desconto e validacoes encadeadas vivem misturados com acesso a dados ou com handler HTTP, sem camada de service/controller distinta. |
| 8 | **MEDIUM** | N+1 Query | `models.py:171-201` e `models.py:203-233` | Para cada pedido, abre cursor para itens; para cada item, outro cursor para produto. 1 + N + NxM queries onde 1 JOIN resolveria. |
| 9 | **MEDIUM** | Missing Input Validation | `controllers.py:188-220` | Itens do pedido nao sao validados: `item["produto_id"]` e `item["quantidade"]` sao lidos sem checar tipo, presenca ou limite. |
| 10 | **LOW** | Magic Numbers | `models.py:257-262` | Faixas de desconto (`> 10000`, `> 5000`, `> 1000`) e percentuais (`0.1`, `0.05`, `0.02`) hardcoded sem nome. |
| 11 | **LOW** | Print como logging | `controllers.py:8, 11, 57, 106, 161, 179, 182, 208-210, 219, 248, 250` | Uso extensivo de `print(...)` para diagnostico em vez de `logging`. Impossivel controlar verbosity em producao. |

### Projeto 2 — ecommerce-api-legacy (Node.js/Express)

**Stack**: Node.js + Express 4.18 + sqlite3 (in-memory)
**Arquitetura atual**: God Class — toda a aplicacao em `src/AppManager.js` (~140 linhas), inicializado por um `app.js` minimalista.
**Dominio**: LMS (Learning Management System) com fluxo de checkout — usuarios, cursos, matriculas, pagamentos, auditoria.

| # | Severidade | Anti-pattern | Localizacao | Por que e relevante |
|---|------------|--------------|-------------|---------------------|
| 1 | **CRITICAL** | Hardcoded Credentials de producao | `src/utils.js:1-7` | Chave do gateway de pagamento (`pk_live_...`), senha de DB de producao e SMTP user — todos em texto puro, exportados como `config`. |
| 2 | **CRITICAL** | God Class | `src/AppManager.js:4-141` | Uma classe unica instancia DB, cria schema, popula seeds, registra rotas, processa pagamento, calcula relatorio financeiro e deleta usuarios. |
| 3 | **CRITICAL** | Senha fraca + crypto caseiro | `src/utils.js:17-23` e `AppManager.js:68` | Funcao `badCrypto` faz "hash" concatenando substrings de base64 em loop — completamente reversivel. |
| 4 | **CRITICAL** | Callback Hell sem atomicidade | `AppManager.js:37-76` | Inserts em `users`, `enrollments`, `payments`, `audit_logs` aninhados em callbacks, sem transacao. Falha no meio = banco inconsistente. |
| 5 | **HIGH** | Mutable Global State | `src/utils.js:9-10` | Cache e contador globais mutaveis em modulo importado por toda a app. |
| 6 | **HIGH** | Callback Hell em relatorio | `AppManager.js:80-129` | 4 niveis de callbacks aninhados com contadores manuais. |
| 7 | **HIGH** | Sem Error Handling Centralizado | toda a aplicacao | Nao ha middleware de erro Express. Erros tratados ad-hoc. |
| 8 | **HIGH** | Validacao de pagamento por prefixo | `AppManager.js:46` | `cc.startsWith("4") ? "PAID" : "DENIED"` — placeholder de validacao que confunde logica de negocio com mock. |
| 9 | **MEDIUM** | Falta de Input Validation | `AppManager.js:29-35` | Aceita campos sem validacao de email, forca de senha, formato do cartao. |
| 10 | **MEDIUM** | Inconsistencia de naming | `AppManager.js:29-33` vs `AppManager.js:50, 89, 102` | Aliases curtos no contrato HTTP que nao casam com nomes do banco. |
| 11 | **MEDIUM** | Delete sem cascade | `AppManager.js:131-137` | Deleta `users` mas deixa `enrollments` e `payments` orfaos. |
| 12 | **LOW** | Magic numbers | `AppManager.js:46`, `utils.js:19, 22` | Loop de `10000` iteracoes no hash, substrings sem constante. |
| 13 | **LOW** | Bad naming / console.log com dados sensiveis | `AppManager.js:45` | Numero do cartao e chave do gateway em log de producao. |

### Projeto 3 — task-manager-api (Python/Flask)

**Stack**: Python 3 + Flask + Flask-SQLAlchemy + flask-cors + SQLite
**Arquitetura atual**: parcialmente organizada — pastas `models/`, `routes/`, `services/`, `utils/` existem, mas a divisao e incompleta (rotas tem regra de negocio, nao ha camada de controller, falta error handler central).
**Dominio**: Task Manager (tasks, users, categories, reports).

| # | Severidade | Anti-pattern | Localizacao | Por que e relevante |
|---|------------|--------------|-------------|---------------------|
| 1 | **CRITICAL** | Hardcoded Credentials | `app.py:13` e `services/notification_service.py:7-10` | `SECRET_KEY = 'super-secret-key-123'` no `app.py`; SMTP user e senha literais no `NotificationService`. |
| 2 | **CRITICAL** | Hash de senha com MD5 | `models/user.py:27-32` | `set_password` e `check_password` usam `hashlib.md5`. MD5 e quebrado para hash de senha; sem salt, sem KDF. |
| 3 | **HIGH** | Business Logic em Routes | `routes/task_routes.py:11-63`, `routes/report_routes.py:12-101`, `routes/user_routes.py:42-90` | Rotas com 50-90 linhas cada, fazendo calculo, hidratacao, validacao e estatistica — sem camada de controller/service. |
| 4 | **HIGH** | API Deprecated — `datetime.utcnow()` | `models/task.py:15-16, 52`, `models/user.py:14`, multiplas rotas | `datetime.utcnow()` foi marcado como deprecated em Python 3.12+. Substituir por `datetime.now(timezone.utc)`. |
| 5 | **HIGH** | Senha exposta na resposta JSON | `models/user.py:16-25` e `routes/user_routes.py:85-86` | `to_dict()` inclui o campo `password` (hash). O endpoint retorna esse dict no response — vaza o hash. |
| 6 | **MEDIUM** | N+1 Query | `routes/task_routes.py:41-57`, `routes/user_routes.py:10-25`, `routes/report_routes.py:53-68` | Multiplos pontos onde um JOIN/eager load resolveria. |
| 7 | **MEDIUM** | Code Duplication — calculo de "overdue" | `models/task.py:50-60` e 5+ outros lugares | A mesma logica aparece em 5 lugares. Ja existe `Task.is_overdue()` no model — nao e usado. |
| 8 | **MEDIUM** | `to_dict` duplicado | `models/task.py:23-36` vs `routes/task_routes.py:18-28` | Codigo duplicado que vai divergir. |
| 9 | **MEDIUM** | Bare `except:` engole excecao | `routes/task_routes.py:62, 137, 204, 236` e varios outros | `except:` sem tipo captura `KeyboardInterrupt`/`SystemExit` e mascara bugs. |
| 10 | **LOW** | Magic Numbers / String literals | Listas `['pending', 'in_progress', 'done', 'cancelled']` em 7+ lugares | Constantes existem em `utils/helpers.py` mas nao sao importadas/usadas pelas rotas. |
| 11 | **LOW** | Bad Variable Naming | `routes/task_routes.py:16`, `routes/user_routes.py:14`, `routes/report_routes.py:33` | Variaveis de uma letra dentro de loops longos com regra de negocio. |
| 12 | **LOW** | Imports Not Used | `routes/task_routes.py:7`, `routes/user_routes.py:6`, `app.py:7` | Imports legados que poluem o codigo e confundem o leitor. |

---

## B) Construcao da Skill

### Decisoes de Design

A skill foi estruturada com o `SKILL.md` como orquestrador central (prompt de alto nivel) e 5 arquivos de referencia em Markdown como base de conhecimento de dominio. A separacao em fases sequenciais (Analise -> Auditoria -> Refatoracao) garante que o agente nunca modifica codigo sem antes entender a stack e sem aprovacao humana explicita.

**Estrutura de arquivos:**

```
.claude/skills/refactor-arch/
├── SKILL.md                              # Orquestrador: define as 3 fases e regras
└── references/
    ├── project-analysis.md               # Heuristicas de deteccao de stack
    ├── anti-patterns-catalog.md          # 15 anti-patterns com sinais de deteccao
    ├── audit-report-template.md          # Template padronizado do relatorio
    ├── mvc-architecture.md               # Regras do padrao MVC alvo
    └── refactoring-playbook.md           # 10 transformacoes com antes/depois
```

**Decisao 1 — Carregamento sob demanda:** O SKILL.md instrui o agente a carregar cada arquivo de referencia apenas quando entra na fase correspondente (ex.: `anti-patterns-catalog.md` so na Fase 2). Isso evita poluir o contexto com informacao irrelevante para a fase atual.

**Decisao 2 — Sinais de deteccao concretos em vez de descricoes vagas:** Cada anti-pattern no catalogo inclui padroes regex e heuristicas acionaveis (ex.: "arquivo com >300 linhas concentrando 3+ responsabilidades", "concatenacao de strings em queries SQL"). Isso evita falsos positivos e torna a deteccao reprodutivel.

**Decisao 3 — Pausa obrigatoria entre Fase 2 e 3:** O SKILL.md define como principio nao-negociavel que o agente deve imprimir o relatorio e pedir `[y/n]` antes de modificar qualquer arquivo. Isso da ao humano a chance de revisar findings e rejeitar se necessario.

**Decisao 4 — Validacao real ao final:** A Fase 3 exige que o agente inicie a aplicacao e teste endpoints reais, nao apenas declare sucesso. Isso pega erros de import, dependencias faltantes e rotas quebradas.

### Anti-patterns incluidos no catalogo e justificativa

O catalogo contem **15 anti-patterns** distribuidos em 4 severidades:

| Severidade | Anti-patterns | Justificativa |
|------------|---------------|---------------|
| CRITICAL (4) | God Class, Hardcoded Credentials, SQL Injection, Unsafe eval/exec | Representam os problemas mais graves encontrados na analise manual — presentes nos 3 projetos (especialmente Hardcoded Credentials que aparece em todos). |
| HIGH (4) | Business Logic em Routes, Tight Coupling, Mutable Global State, Sem Error Handling | Violacoes arquiteturais que impedem testabilidade e manutencao — encontradas em todos os projetos em graus variados. |
| MEDIUM (4) | N+1 Query, Code Duplication, Missing Input Validation, Deprecated APIs | Problemas de performance e padronizacao presentes nos 3 projetos. Deprecated APIs foi incluido especificamente para detectar `datetime.utcnow()` no projeto 3 e `new Buffer()` patterns em Node.js. |
| LOW (3) | Magic Numbers, Bad Variable Naming, Dead Code | Melhorias de legibilidade de menor impacto, mas que indicam falta de cuidado com o codigo. |

A inclusao de **Deprecated APIs** como item obrigatorio do catalogo foi motivada pelo projeto 3 (task-manager-api) que usa extensivamente `datetime.utcnow()` — deprecated desde Python 3.12. O catalogo lista equivalentes modernos tanto para Python quanto para Node.js.

### Garantia de agnosticismo de tecnologia

A skill foi projetada para funcionar em qualquer stack seguindo estas estrategias:

1. **Fase 1 detecta antes de agir:** O SKILL.md instrui explicitamente "Nunca assuma a stack — detecte primeiro". O `project-analysis.md` contem heuristicas baseadas em manifestos (`requirements.txt` -> Python, `package.json` -> Node.js) e extensoes de arquivo.

2. **Sinais de deteccao multi-linguagem:** Cada anti-pattern no catalogo lista sinais tanto para Python quanto para Node.js. Ex.: SQL Injection lista `f"..."` para Python e template literals `` `${...}` `` para Node.

3. **Playbook com exemplos bilinguais:** As transformacoes no playbook incluem exemplos "antes/depois" tanto em Python/Flask quanto em Node.js/Express.

4. **Estrutura MVC adaptavel:** O `mvc-architecture.md` define a estrutura alvo em termos de camadas (Models, Views/Routes, Controllers, Config, Middlewares) sem acoplar a convencoes especificas de framework.

5. **Validacao nos 3 projetos:** A skill foi testada e executada com sucesso em 2 projetos Python/Flask (com niveis de organizacao diferentes) e 1 projeto Node.js/Express, confirmando o agnosticismo.

### Desafios encontrados e solucoes

1. **Projeto 3 ja parcialmente organizado:** O task-manager-api ja tinha pastas `models/`, `routes/`, `services/`. O desafio foi fazer a skill identificar que, apesar da estrutura existente, havia problemas graves (MD5, credenciais, logica em rotas). A solucao foi definir sinais de deteccao que olham o *conteudo* dos arquivos, nao apenas a estrutura de pastas.

2. **Equilibrio entre rigor e falsos positivos:** Inicialmente a skill flagava todo `print()` como problema. Ajustei o catalogo para classificar prints como LOW e focar a atencao da skill nos problemas CRITICAL/HIGH que realmente impedem o projeto de evoluir.

3. **Validacao pos-refatoracao:** Garantir que a aplicacao funciona apos a refatoracao exigiu que o playbook fosse preciso nos imports e entry points. Iteracoes foram necessarias ate a Fase 3 produzir codigo que inicia sem erros.

---

## C) Resultados

### Resumo dos Relatorios de Auditoria

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total |
|---------|----------|------|--------|-----|-------|
| 1 - code-smells-project | 5 | 4 | 3 | 3 | **15** |
| 2 - ecommerce-api-legacy | 5 | 4 | 3 | 3 | **15** |
| 3 - task-manager-api | 3 | 4 | 5 | 4 | **16** |

Todos os 3 projetos atingiram o criterio minimo obrigatorio: >= 5 findings com pelo menos 1 CRITICAL ou HIGH.

### Comparacao Antes/Depois

#### Projeto 1 — code-smells-project

**Antes:**
```
code-smells-project/
├── app.py              # Entry point + rotas admin + SQL endpoint aberto
├── controllers.py      # 13 handlers, 4 dominios, ~290 linhas
├── models.py           # Queries + regras + formatacao, ~315 linhas
├── database.py         # Conexao global mutavel + seed com senhas em texto
└── requirements.txt
```

**Depois (MVC):**
```
code-smells-project/
├── app.py                          # Composition root limpo
├── config/
│   ├── settings.py                 # SECRET_KEY via env var
│   └── constants.py                # Faixas de desconto, categorias
├── models/
│   ├── database.py                 # Conexao encapsulada, sem global state
│   ├── produto_model.py            # Queries parametrizadas
│   ├── usuario_model.py            # Hash com bcrypt
│   ├── pedido_model.py             # JOINs em vez de N+1
│   └── relatorio_model.py          # Logica de relatorio isolada
├── controllers/
│   ├── produto_controller.py       # Validacao + orquestracao
│   ├── usuario_controller.py
│   ├── pedido_controller.py
│   └── relatorio_controller.py
├── views/
│   ├── produto_routes.py           # Rotas finas, delegam ao controller
│   ├── usuario_routes.py
│   ├── pedido_routes.py
│   ├── relatorio_routes.py
│   └── index_routes.py
├── middlewares/
│   └── error_handler.py            # Tratamento de erro centralizado
└── requirements.txt
```

#### Projeto 2 — ecommerce-api-legacy

**Antes:**
```
ecommerce-api-legacy/
├── src/
│   ├── app.js              # Cria Express + instancia AppManager
│   ├── AppManager.js       # God Class: DB + rotas + pagamento + relatorio
│   └── utils.js            # Credenciais + crypto caseiro + global state
├── api.http
└── package.json
```

**Depois (MVC):**
```
ecommerce-api-legacy/
├── src/
│   ├── app.js                      # Composition root com middleware de erro
│   ├── config/
│   │   ├── settings.js             # Credenciais via process.env
│   │   └── constants.js            # Constantes nomeadas
│   ├── models/
│   │   ├── userModel.js            # bcrypt em vez de badCrypto
│   │   ├── courseModel.js
│   │   ├── enrollmentModel.js
│   │   ├── paymentModel.js
│   │   └── auditLogModel.js
│   ├── controllers/
│   │   ├── checkoutController.js   # Transacao atomica (BEGIN/COMMIT)
│   │   ├── reportController.js     # async/await em vez de callback hell
│   │   └── userController.js       # Delete com cascade
│   ├── routes/
│   │   ├── checkoutRoutes.js       # Rotas finas
│   │   ├── reportRoutes.js
│   │   └── userRoutes.js
│   ├── lib/
│   │   ├── db.js                   # Conexao promisificada
│   │   └── paymentGateway.js       # Gateway injetavel (mock/real)
│   └── middlewares/
│       └── errorHandler.js         # Error handling centralizado
├── api.http
└── package.json
```

#### Projeto 3 — task-manager-api

**Antes:**
```
task-manager-api/
├── app.py              # Entry point com SECRET_KEY hardcoded
├── database.py         # SQLAlchemy setup
├── seed.py
├── models/
│   ├── task.py         # datetime.utcnow() deprecated
│   └── user.py         # MD5 password hash, senha no to_dict
├── routes/
│   ├── task_routes.py  # 50+ linhas por handler com logica de negocio
│   ├── user_routes.py  # Hash exposto no response
│   └── report_routes.py # 90 linhas de calculo inline
├── services/
│   └── notification_service.py  # Dead code com credenciais SMTP
└── utils/
    └── helpers.py      # Constantes definidas mas nao importadas
```

**Depois (MVC):**
```
task-manager-api/
├── app.py                          # Composition root limpo
├── database.py
├── seed.py
├── config/
│   ├── settings.py                 # Credenciais via env var
│   └── constants.py                # VALID_STATUSES, VALID_ROLES centrais
├── models/
│   ├── task.py                     # datetime.now(timezone.utc)
│   └── user.py                     # bcrypt + to_dict sem password
├── controllers/
│   ├── task_controller.py          # Logica extraida das rotas
│   ├── user_controller.py
│   └── report_controller.py
├── views/
│   ├── task_routes.py              # Rotas finas delegando ao controller
│   ├── user_routes.py
│   └── report_routes.py
├── middlewares/
│   └── error_handler.py            # @app.errorhandler centralizado
├── services/
│   └── notification_service.py     # Config injetada, sem hardcoded
└── utils/
    └── helpers.py                  # Imports limpos
```

### Checklist de Validacao

#### Projeto 1 — code-smells-project

**Fase 1 — Analise**
- [x] Linguagem detectada corretamente (Python)
- [x] Framework detectado corretamente (Flask 3.1.1)
- [x] Dominio da aplicacao descrito corretamente (E-commerce API)
- [x] Numero de arquivos analisados condiz com a realidade (4 files)

**Fase 2 — Auditoria**
- [x] Relatorio segue o template definido nos arquivos de referencia
- [x] Cada finding tem arquivo e linhas exatos
- [x] Findings ordenados por severidade (CRITICAL -> LOW)
- [x] Minimo de 5 findings identificados (15 encontrados)
- [x] Skill pausa e pede confirmacao antes da Fase 3

**Fase 3 — Refatoracao**
- [x] Estrutura de diretorios segue padrao MVC
- [x] Configuracao extraida para modulo de config (sem hardcoded)
- [x] Models criados para abstrair dados (1 por dominio)
- [x] Views/Routes separadas para roteamento
- [x] Controllers concentram o fluxo da aplicacao
- [x] Error handling centralizado (middlewares/error_handler.py)
- [x] Entry point claro (app.py como composition root)
- [x] Aplicacao inicia sem erros
- [x] Endpoints originais respondem corretamente

#### Projeto 2 — ecommerce-api-legacy

**Fase 1 — Analise**
- [x] Linguagem detectada corretamente (Node.js)
- [x] Framework detectado corretamente (Express 4.18.2)
- [x] Dominio da aplicacao descrito corretamente (LMS API com checkout)
- [x] Numero de arquivos analisados condiz com a realidade (3 files)

**Fase 2 — Auditoria**
- [x] Relatorio segue o template definido nos arquivos de referencia
- [x] Cada finding tem arquivo e linhas exatos
- [x] Findings ordenados por severidade (CRITICAL -> LOW)
- [x] Minimo de 5 findings identificados (15 encontrados)
- [x] Skill pausa e pede confirmacao antes da Fase 3

**Fase 3 — Refatoracao**
- [x] Estrutura de diretorios segue padrao MVC
- [x] Configuracao extraida para modulo de config (process.env)
- [x] Models criados para abstrair dados (5 models)
- [x] Views/Routes separadas para roteamento
- [x] Controllers concentram o fluxo da aplicacao
- [x] Error handling centralizado (middlewares/errorHandler.js)
- [x] Entry point claro (src/app.js)
- [x] Aplicacao inicia sem erros
- [x] Endpoints originais respondem corretamente

#### Projeto 3 — task-manager-api

**Fase 1 — Analise**
- [x] Linguagem detectada corretamente (Python)
- [x] Framework detectado corretamente (Flask 3.0.0 + Flask-SQLAlchemy 3.1.1)
- [x] Dominio da aplicacao descrito corretamente (Task Manager)
- [x] Numero de arquivos analisados condiz com a realidade (9 files)

**Fase 2 — Auditoria**
- [x] Relatorio segue o template definido nos arquivos de referencia
- [x] Cada finding tem arquivo e linhas exatos
- [x] Findings ordenados por severidade (CRITICAL -> LOW)
- [x] Minimo de 5 findings identificados (16 encontrados)
- [x] Deteccao de APIs deprecated incluida (datetime.utcnow())
- [x] Skill pausa e pede confirmacao antes da Fase 3

**Fase 3 — Refatoracao**
- [x] Estrutura de diretorios segue padrao MVC
- [x] Configuracao extraida para modulo de config (sem hardcoded)
- [x] Models mantidos e corrigidos (bcrypt, timezone-aware)
- [x] Views/Routes separadas para roteamento
- [x] Controllers concentram o fluxo da aplicacao
- [x] Error handling centralizado (middlewares/error_handler.py)
- [x] Entry point claro (app.py)
- [x] Aplicacao inicia sem erros
- [x] Endpoints originais respondem corretamente

### Observacoes sobre comportamento em stacks diferentes

- **Projeto 1 (Python/Flask monolitico):** A skill teve maior volume de transformacoes — precisou criar toda a estrutura MVC do zero, separar um God Module em 4 modulos e reescrever todas as queries SQL para usar placeholders parametrizados.

- **Projeto 2 (Node.js/Express):** A skill adaptou-se corretamente a convencoes Node (camelCase, `module.exports`, `async/await`). A transformacao principal foi decompor o `AppManager.js` (God Class de 141 linhas) em controllers, models e routes separados, alem de promisificar callbacks.

- **Projeto 3 (Python/Flask parcialmente organizado):** Caso mais interessante — a skill reconheceu que ja havia alguma estrutura (pastas models/, routes/) e focou em *melhorar* o que existia em vez de recria-lo do zero. Adicionou a camada de controllers faltante, corrigiu o hash MD5 para bcrypt, substituiu `datetime.utcnow()` por `datetime.now(timezone.utc)`, e centralizou error handling.

---

## D) Como Executar

### Pre-requisitos

1. **Claude Code** instalado e configurado (com chave de API ativa)
2. **Python 3.10+** com `pip` (para projetos 1 e 3)
3. **Node.js 18+** com `npm` (para projeto 2)
4. **Git** para clonar o repositorio

### Instalacao

```bash
git clone https://github.com/<seu-usuario>/mba-ia-refactor-projects-skill.git
cd mba-ia-refactor-projects-skill
```

### Executando a Skill

#### Projeto 1 — code-smells-project

```bash
cd code-smells-project
pip install -r requirements.txt
claude "/refactor-arch"
```

A skill vai:
1. Detectar Python + Flask 3.1.1 (Fase 1)
2. Gerar relatorio com 15 findings e salvar em `reports/audit-project-1.md` (Fase 2)
3. Perguntar `Proceed with refactoring? [y/n]` — responda `y`
4. Refatorar para MVC e validar (Fase 3)

#### Projeto 2 — ecommerce-api-legacy

```bash
cd ecommerce-api-legacy
npm install
claude "/refactor-arch"
```

A skill vai:
1. Detectar Node.js + Express 4.18.2 (Fase 1)
2. Gerar relatorio com 15 findings e salvar em `reports/audit-project-2.md` (Fase 2)
3. Perguntar `Proceed with refactoring? [y/n]` — responda `y`
4. Refatorar para MVC e validar (Fase 3)

#### Projeto 3 — task-manager-api

```bash
cd task-manager-api
pip install -r requirements.txt
claude "/refactor-arch"
```

A skill vai:
1. Detectar Python + Flask 3.0.0 + Flask-SQLAlchemy (Fase 1)
2. Gerar relatorio com 16 findings incluindo APIs deprecated (Fase 2)
3. Perguntar `Proceed with refactoring? [y/n]` — responda `y`
4. Refatorar para MVC e validar (Fase 3)

### Validando que a refatoracao funcionou

#### Projeto 1 (Python/Flask)

```bash
cd code-smells-project
python app.py
# Em outro terminal:
curl http://localhost:5000/produtos
curl http://localhost:5000/usuarios
curl http://localhost:5000/pedidos
curl http://localhost:5000/health
```

#### Projeto 2 (Node.js/Express)

```bash
cd ecommerce-api-legacy
node src/app.js
# Em outro terminal:
curl http://localhost:3000/api/admin/financial-report
curl -X POST http://localhost:3000/api/checkout -H "Content-Type: application/json" -d '{"name":"Test","email":"test@test.com","password":"123456","course_id":1,"card_number":"4111111111111111"}'
```

#### Projeto 3 (Python/Flask)

```bash
cd task-manager-api
python app.py
# Em outro terminal:
curl http://localhost:5000/tasks
curl http://localhost:5000/users
curl http://localhost:5000/reports/summary
```

Todos os endpoints devem retornar status 200 com dados JSON validos.

---

## Estrutura do Repositorio

```
mba-ia-refactor-projects-skill/
├── README.md
├── code-smells-project/
│   ├── .claude/skills/refactor-arch/    # Skill original
│   ├── app.py                           # Refatorado (MVC)
│   ├── config/
│   ├── controllers/
│   ├── models/
│   ├── views/
│   └── middlewares/
├── ecommerce-api-legacy/
│   ├── .claude/skills/refactor-arch/    # Copia da skill
│   └── src/                             # Refatorado (MVC)
│       ├── app.js
│       ├── config/
│       ├── controllers/
│       ├── models/
│       ├── routes/
│       ├── lib/
│       └── middlewares/
├── task-manager-api/
│   ├── .claude/skills/refactor-arch/    # Copia da skill
│   ├── app.py                           # Refatorado (MVC)
│   ├── config/
│   ├── controllers/
│   ├── models/
│   ├── views/
│   └── middlewares/
└── reports/
    ├── audit-project-1.md               # 15 findings (5C/4H/3M/3L)
    ├── audit-project-2.md               # 15 findings (5C/4H/3M/3L)
    └── audit-project-3.md               # 16 findings (3C/4H/5M/4L)
```

## Referencias

- [Claude Code: Skills](https://docs.anthropic.com/en/docs/claude-code/skills)
- [Claude Code: Overview](https://docs.anthropic.com/en/docs/claude-code/overview)
- [The Complete Guide to Building Skills for Claude (PDF)](https://resources.anthropic.com/hubfs/The-Complete-Guide-to-Building-Skill-for-Claude.pdf)
- [Equipping Agents for the Real World with Agent Skills](https://claude.com/blog/equipping-agents-for-the-real-world-with-agent-skills)
