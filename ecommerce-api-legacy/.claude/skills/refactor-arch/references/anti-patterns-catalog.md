# Catálogo de Anti-Patterns — Fase 2

Este catálogo lista 15 anti-patterns que a Fase 2 deve detectar, classificados por severidade. Para cada um, há **sinais de detecção concretos** (não use intuição: aplique os sinais).

## Escala de severidade

- **CRITICAL** — falhas graves de arquitetura ou segurança que impedem o funcionamento correto, expõem dados sensíveis, ou violam completamente a separação de responsabilidades.
- **HIGH** — fortes violações do padrão MVC/SOLID que dificultam manutenção e testes.
- **MEDIUM** — problemas de padronização, duplicação ou gargalos de performance moderada.
- **LOW** — melhorias de legibilidade, nomenclatura, magic numbers.

Quando um sinal aparece em mais de uma categoria, **classifique pela mais alta** que se aplica.

---

## CRITICAL

### 1. God Class / God Module
**Severidade**: CRITICAL
**Sinais**:
- Arquivo único com >300 linhas concentrando 3+ responsabilidades distintas (rotas + queries SQL + validação + formatação).
- Uma classe com >15 métodos públicos cobrindo múltiplos domínios de negócio.
- Imports do tipo "tudo em um lugar": `flask`, `sqlite3`, `json`, `re`, formatadores, validadores no mesmo arquivo.
- Nome do arquivo é genérico: `Manager`, `Helper`, `Utils`, `Service` sem qualificador.

**Exemplo de gatilho**: `models.py` com 350 linhas que define produto, usuário, pedido **e** faz queries SQL **e** valida payload.

**Impacto**: impossível testar em isolamento, qualquer mudança afeta tudo, alto risco de regressão.

**Recomendação**: ver Playbook §1 (Separação por domínio).

---

### 2. Hardcoded Credentials
**Severidade**: CRITICAL
**Sinais** (regex sugeridas):
- `SECRET_KEY\s*=\s*['"]\S+['"]`
- `password\s*=\s*['"]\S+['"]` (senhas literais)
- `api[_-]?key\s*=\s*['"]\S+['"]`
- `mongodb://\S+:\S+@`, `postgres://\S+:\S+@` com credenciais embutidas.
- Tokens JWT/Bearer/`Basic` literais.

**Falso positivo a evitar**: placeholders óbvios como `your-secret-here`, `<replace-me>`, valores em `*.example`.

**Impacto**: vazamento em commits públicos, impossibilidade de rotacionar segredos.

**Recomendação**: ver Playbook §2 (Config + env vars).

---

### 3. SQL Injection
**Severidade**: CRITICAL
**Sinais**:
- Concatenação de strings em queries: `"SELECT * FROM users WHERE id = " + user_id`.
- f-strings/template strings em queries: `f"... WHERE name = '{name}'"`, `` `... WHERE id = ${id}` ``.
- `.format()` em SQL: `"... WHERE x = {}".format(x)`.
- Em Node: `db.query("... " + req.body.x)`, `db.query(\`... ${...}\`)`.

**Não-gatilho**: queries com placeholders parametrizados (`?`, `$1`, `:name`) e bind via driver.

**Impacto**: vulnerabilidade exploitable; usuário malicioso pode ler/alterar/destruir o banco.

**Recomendação**: ver Playbook §3 (Parameterized queries).

---

### 4. Unsafe `eval` / `exec` / `Function`
**Severidade**: CRITICAL
**Sinais**:
- Python: `eval(...)`, `exec(...)`, `compile(...)` recebendo strings derivadas de input externo (request body, query string).
- Node: `eval(...)`, `new Function(...)`, `vm.runInNewContext` com strings de fora.
- `setTimeout("string", ...)` ou `setInterval("string", ...)`.

**Impacto**: RCE (Remote Code Execution). Mesmo sem input externo direto, é uma faca apontada para o pé.

**Recomendação**: substituir por parsing estruturado (JSON, AST) ou lookup em dict/map.

---

## HIGH

### 5. Business Logic em Controllers / Routes
**Severidade**: HIGH
**Sinais**:
- Função de rota (`@app.route`, `app.get`, `router.post`) com >40 linhas.
- Cálculos, regras de negócio, transformações de dados ou queries diretas dentro do handler HTTP.
- Múltiplos `if/elif` decidindo regra de negócio dentro da rota.
- Acesso direto a `db.execute(...)` ou ORM dentro do handler.

**Não-gatilho**: handler que apenas faz parse de input, chama um controller/service e formata a resposta.

**Impacto**: lógica não-reutilizável e não-testável sem montar request HTTP fake.

**Recomendação**: Playbook §4 (Extrair Controller layer).

---

### 6. Tight Coupling / Sem Injeção de Dependência
**Severidade**: HIGH
**Sinais**:
- Instanciação direta de dependências dentro de funções/métodos: `db = sqlite3.connect(...)`, `client = SomeSDK()`.
- Imports de submódulos concretos no topo de arquivos de regra de negócio (em vez de injetar interfaces).
- Singletons globais acessados via import em qualquer lugar.

**Impacto**: impossível trocar implementação ou mockar em testes.

**Recomendação**: Playbook §5 (Injeção via construtor).

---

### 7. Mutable Global State
**Severidade**: HIGH
**Sinais**:
- Listas/dicts de módulo mutados em runtime: `USERS = []`, `CACHE = {}` no topo do arquivo, alterados por handlers.
- Variáveis `global` dentro de funções de rota.
- Em Node: `let users = []` no topo do arquivo de rotas, mutado em handlers.

**Não-gatilho**: constantes imutáveis (`MAX_RETRIES = 3`).

**Impacto**: corrupção em ambientes multi-thread/multi-worker; testes com side effects compartilhados.

**Recomendação**: Playbook §6 (Encapsular estado em instância).

---

### 8. Sem Error Handling Centralizado
**Severidade**: HIGH
**Sinais**:
- Múltiplos handlers fazem `try/except Exception: return jsonify({"error": ...}), 500` repetidamente.
- Ausência total de `try/except` em handlers que fazem I/O (banco, HTTP externo).
- Em Express: ausência de middleware de erro (`app.use((err, req, res, next) => ...)`); handlers passam erros para `next` sem nada para tratá-los.
- Stack traces vazando para o cliente em produção.

**Impacto**: experiência inconsistente de erro; difícil instrumentar logging/monitoramento.

**Recomendação**: Playbook §8 (Error handler centralizado).

---

## MEDIUM

### 9. N+1 Query
**Severidade**: MEDIUM
**Sinais**:
- `for` loop iterando uma coleção e, dentro, fazendo `db.execute(...)` ou chamada de ORM por item.
- Em ORM: acessar atributo lazy-loaded dentro de loop sem `joinedload`/`include`/`populate`.
- Listar entidades e, depois, em cima de cada uma, buscar o relacionamento.

**Impacto**: latência cresce linearmente com tamanho do conjunto; ponto comum de degradação em produção.

**Recomendação**: Playbook §7 (JOIN / eager loading).

---

### 10. Code Duplication
**Severidade**: MEDIUM
**Sinais**:
- Blocos de 5+ linhas idênticos (modulo nomes de variável) em 2+ arquivos.
- Mesma transformação de dados (formatação, parsing de datas, hash de senha) reescrita em vários handlers.
- Validação semelhante (`if not x: return 400`) repetida sem helper.

**Impacto**: bug fixes precisam ser replicados em N lugares; deriva de comportamento.

**Recomendação**: extrair para módulo utilitário ou método de classe; aplicar DRY com cuidado (não force abstração prematura).

---

### 11. Missing Input Validation
**Severidade**: MEDIUM
**Sinais**:
- Handler usa `request.json["campo"]` ou `req.body.campo` sem checar presença/tipo.
- Conversões diretas (`int(request.args["id"])`) sem `try/except` ou validador.
- Sem schema de validação (Marshmallow/Pydantic/Joi/Zod) e o projeto faz I/O com base nesses inputs.

**Impacto**: 500s aleatórios, comportamento imprevisível com payload malformado.

**Recomendação**: validação centralizada em controllers, com schema ou checagens explícitas; respostas 400 consistentes.

---

### 12. Deprecated APIs
**Severidade**: MEDIUM
**Sinais por linguagem**:

**Python**:
- `datetime.utcnow()` → deprecated em Python 3.12+. Use `datetime.now(timezone.utc)`.
- `dict.has_key(...)` → removido em Python 3. Use `key in dict`.
- `imp` (módulo) → removido. Use `importlib`.
- `collections.Mapping` (em vez de `collections.abc.Mapping`).
- `flask.Markup` (movido para `markupsafe`).
- `flask.json.JSONEncoder` em Flask 2.3+ (substituído pela API de provedores).

**Node.js / Express**:
- `new Buffer(x)` → use `Buffer.from(x)` / `Buffer.alloc(n)`.
- `fs.exists` → use `fs.existsSync` ou `fs.access`.
- `crypto.createCipher` (sem IV) → use `createCipheriv`.
- `request` (npm) — abandonado. Use `node-fetch`, `axios`, ou `fetch` nativo.
- `body-parser` standalone em Express 4.16+ → use `express.json()` / `express.urlencoded()`.
- Callback errado em middleware (sem `next`) — não exatamente deprecated mas idiomatic-violation forte.
- `process.binding(...)` → API privada deprecated.

**Geral**:
- `Object.observe` em JS (removido).
- jQuery em projeto novo Node API-only (irrelevante mas vale flagar se aparecer).

**Impacto**: builds falhando em versões futuras da runtime; warnings de segurança.

**Recomendação**: Playbook §9 (APIs modernas).

---

## LOW

### 13. Magic Numbers
**Severidade**: LOW
**Sinais**:
- Literais numéricos em meio a código sem nome (exceto `0`, `1`, `-1`, comuns em índices).
- Exemplos: `if status == 7`, `time.sleep(86400)`, `if len(x) > 256`, `setTimeout(fn, 30000)`.

**Não-gatilho**: status HTTP (`return ..., 200`), `len(x) == 0`.

**Recomendação**: extrair para constante nomeada (`MAX_USERNAME_LEN = 256`).

---

### 14. Bad Variable Naming
**Severidade**: LOW
**Sinais**:
- Variáveis de uma letra fora de loops/comprehensions (`x`, `y`, `z` em handlers).
- `data`, `temp`, `result`, `obj` sem qualificador, em escopo amplo.
- Abreviações obscuras: `usr`, `prdct`, `qty_t`.

**Recomendação**: renomear para nomes descritivos. Em loops curtos, `i`, `j` são aceitáveis.

---

### 15. Dead Code
**Severidade**: LOW
**Sinais**:
- Imports não usados.
- Funções/classes definidas mas não chamadas em lugar nenhum do projeto.
- Blocos comentados grandes (5+ linhas comentadas em sequência).
- Branches inalcançáveis (`if False:`).

**Recomendação**: remover. `git` preserva histórico — comentário não é backup.

---

## Tabela-resumo

| # | Anti-pattern | Severidade |
|---|--------------|------------|
| 1 | God Class / God Module | CRITICAL |
| 2 | Hardcoded Credentials | CRITICAL |
| 3 | SQL Injection | CRITICAL |
| 4 | Unsafe eval/exec/Function | CRITICAL |
| 5 | Business Logic em Controllers | HIGH |
| 6 | Tight Coupling / Sem DI | HIGH |
| 7 | Mutable Global State | HIGH |
| 8 | Sem Error Handling Centralizado | HIGH |
| 9 | N+1 Query | MEDIUM |
| 10 | Code Duplication | MEDIUM |
| 11 | Missing Input Validation | MEDIUM |
| 12 | Deprecated APIs | MEDIUM |
| 13 | Magic Numbers | LOW |
| 14 | Bad Variable Naming | LOW |
| 15 | Dead Code | LOW |
