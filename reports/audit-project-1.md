================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~800 lines of code
Date:    2026-05-02

## Summary
CRITICAL: 5 | HIGH: 4 | MEDIUM: 3 | LOW: 3

## Findings

[CRITICAL] God Class / God Module
File: controllers.py:1-293
Description: Arquivo único com 13 handlers HTTP cobrindo 4 domínios distintos (produtos, usuários, pedidos, relatórios), misturando parsing de request, validação, regra de negócio, logging via print e formatação de resposta.
Impact: Impossível testar handlers em isolamento; qualquer mudança em um domínio impacta os outros; sem separação entre camada de roteamento e lógica de negócio.
Recommendation: Separar em controllers por domínio (produto_controller, usuario_controller, pedido_controller, relatorio_controller) — ver Playbook §1 e §4.

[CRITICAL] God Class / God Module
File: models.py:1-315
Description: Arquivo único concentra acesso a dados e regra de negócio para 4 entidades (produtos, usuarios, pedidos, itens_pedido), incluindo cálculo de desconto faixado em `relatorio_vendas` e busca filtrada com construção de SQL via concatenação.
Impact: Mesmos problemas do controllers.py — alta acoplagem, baixa testabilidade, mudança em uma entidade quebra acidentalmente outra.
Recommendation: Separar em arquivos `models/produto_model.py`, `models/usuario_model.py`, `models/pedido_model.py` — ver Playbook §1.

[CRITICAL] Hardcoded Credentials
File: app.py:7
Description: SECRET_KEY definida como string literal `"minha-chave-super-secreta-123"` no código versionado.
Impact: Credencial vaza em commits públicos; impossível rotacionar sem alterar e redeploy do código; em produção ainda é exposta no /health (ver finding seguinte).
Recommendation: Mover para variável de ambiente lida em `config/settings.py` — ver Playbook §2.

[CRITICAL] Hardcoded Credentials
File: controllers.py:289
Description: O endpoint `/health` retorna no payload o campo `"secret_key": "minha-chave-super-secreta-123"`, expondo a chave a qualquer cliente HTTP autenticado ou não.
Impact: Vazamento ativo da SECRET_KEY pela API em runtime — não basta remover do código, o endpoint atualmente vaza em produção.
Recommendation: Remover o campo do payload de health e mover SECRET_KEY para env var — ver Playbook §2.

[CRITICAL] SQL Injection
File: models.py:28, 47-50, 58-60, 68, 92, 109-111, 127-128, 140, 148-150, 155, 158-160, 163-165, 174, 188, 192, 220, 224, 280, 289-297
Description: Praticamente todas as queries SQL do projeto são construídas via concatenação de strings com input de usuário. O caso mais crítico é `login_usuario` (models.py:109-111): `SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'` — autenticação trivialmente burlável com `' OR '1'='1`. O endpoint `POST /admin/query` (app.py:59-78) ainda permite SQL arbitrário do body sem qualquer auth.
Impact: Vulnerabilidade explorável; usuário malicioso pode ler/alterar/destruir o banco; bypass de autenticação trivial; risco crítico para o negócio.
Recommendation: Substituir todas as queries por placeholders parametrizados (`?` com tupla de bind values) — ver Playbook §3. Remover ou proteger atrás de auth o endpoint `/admin/query`.

[HIGH] Business Logic em Controllers / Routes
File: controllers.py:24-62 (criar_produto), controllers.py:64-96 (atualizar_produto), controllers.py:188-220 (criar_pedido)
Description: Handlers HTTP misturam parsing, validação multi-step e regras de negócio (ex.: lista hardcoded de categorias válidas, cálculo de status de pedido) inline. `criar_produto` tem ~40 linhas com 7 validações encadeadas. Após o INSERT no pedido, o controller dispara "envio de email/SMS/push" via prints (linhas 208-210).
Impact: Lógica não-reutilizável e não-testável sem montar request HTTP fake; side-effects de notificação misturados com fluxo principal; difícil estender com novos canais.
Recommendation: Extrair Controller layer (camada de orquestração) entre rota e model; mover lista de categorias e regra de status para `config/constants.py` — ver Playbook §4.

[HIGH] Tight Coupling / Sem Injeção de Dependência
File: controllers.py:3, models.py:1-2, app.py:4
Description: Controllers, models e composition root importam diretamente `from database import get_db`, sem qualquer abstração ou interface. Models acessam SQLite diretamente; não há possibilidade de trocar implementação ou injetar mock para testes.
Impact: Testes precisam de banco real; impossível trocar SQLite por outro driver sem reescrever todos os models; código altamente acoplado a uma tecnologia específica.
Recommendation: Receber a conexão/abstração do banco via construtor nos models e controllers — ver Playbook §5.

[HIGH] Mutable Global State
File: database.py:4-11
Description: `db_connection = None` global, mutado dentro de `get_db()` na primeira chamada. Conexão é criada com `check_same_thread=False`, indicando uso compartilhado entre threads.
Impact: Em produção com múltiplos workers (gunicorn) ou múltiplas threads, comportamento imprevisível: race conditions na inicialização, conexão única virando gargalo, ou erros de cursor concorrente.
Recommendation: Encapsular em classe `Database` com ciclo de vida explícito; no Flask, usar `g` ou fábrica de conexão por request — ver Playbook §6.

[HIGH] Senhas em texto puro
File: models.py:109-111, models.py:127-128, database.py:76-78
Description: Senhas armazenadas literalmente no banco (`INSERT INTO usuarios ... VALUES ('admin123')`) e comparadas com `WHERE email = '...' AND senha = '...'`. Seed do banco insere `admin@loja.com / admin123`.
Impact: Vazamento do banco expõe todas as senhas em texto; impossibilidade de implementar reset de senha seguro.
Recommendation: Usar bcrypt ou argon2 para hash; nunca armazenar ou comparar senhas em claro — adicionar `passlib`/`bcrypt` às dependências.

[MEDIUM] N+1 Query
File: models.py:171-201 (get_pedidos_usuario), models.py:203-233 (get_todos_pedidos)
Description: Para cada pedido retornado, abre cursor para buscar itens; para cada item, abre outro cursor para buscar o nome do produto. Total: 1 + N + N×M queries onde 1 JOIN resolveria.
Impact: Latência cresce linearmente com pedidos × itens; ponto comum de degradação à medida que o catálogo cresce.
Recommendation: Substituir por uma única query com JOIN entre pedidos, itens_pedido e produtos — ver Playbook §7.

[MEDIUM] Missing Input Validation
File: controllers.py:188-220 (criar_pedido), app.py:59-78 (admin/query)
Description: `criar_pedido` lê `data["itens"]` e dentro do loop acessa `item["produto_id"]` e `item["quantidade"]` sem checar tipo, presença ou limites. `admin/query` aceita qualquer string SQL sem nenhuma validação de schema/escopo.
Impact: 500s aleatórios com payloads malformados; superfície de ataque enorme em /admin/query.
Recommendation: Validar schema do payload (presença, tipo, limites) e remover ou restringir /admin/query. Considerar uso de pydantic ou validação manual centralizada nos controllers.

[MEDIUM] Code Duplication — try/except idêntico em todos os handlers
File: controllers.py — 13 handlers usam o mesmo bloco `try: ... except Exception as e: return jsonify({"erro": str(e)}), 500`
Description: Toda função de controllers.py implementa o mesmo bloco genérico de tratamento de erro, vazando a mensagem da exceção (incluindo possivelmente trecho de SQL) na resposta da API.
Impact: 13 lugares para trocar quando o tratamento mudar; fuga de informação de exceção (incluindo nomes de tabela/coluna em erros de SQL) para o cliente HTTP.
Recommendation: Centralizar em middleware de erro (`@app.errorhandler(Exception)`) que loga e retorna mensagem genérica — ver Playbook §8.

[LOW] Magic Numbers
File: models.py:257-262
Description: Faixas de desconto (`> 10000`, `> 5000`, `> 1000`) e percentuais (`0.1`, `0.05`, `0.02`) em `relatorio_vendas` não têm nomes — qualquer leitor precisa adivinhar a regra de negócio.
Impact: Manutenibilidade ruim; mudança das faixas exige tocar em código em vez de configuração; difícil entender a regra ao ler.
Recommendation: Extrair para `config/constants.py` com nomes como `LIMIAR_DESCONTO_OURO_REAIS = 10000`, `PERCENT_DESCONTO_OURO = 0.10` — ver Playbook §10.

[LOW] Print como logging
File: controllers.py:8, 11, 57, 106, 161, 179, 182, 208-210, 219, 248, 250; app.py:56, 83-86; database.py:55-86 (vários)
Description: Diagnóstico via `print(...)` em vários handlers e na inicialização. Mistura de português, marcação `!!!` e mensagens de "ENVIANDO EMAIL/SMS/PUSH" que são apenas prints, não envios reais.
Impact: Sem controle de verbosidade em produção; difícil filtrar por nível; não vai pra agregador de logs estruturados.
Recommendation: Substituir por `logging.getLogger(__name__)` com níveis (info/warning/error). O dispatch real de notificação fica no controller correspondente.

[LOW] Dead/Confusing code — endpoint /admin/reset-db sem proteção
File: app.py:47-57
Description: Endpoint `POST /admin/reset-db` apaga todas as tabelas do banco sem nenhuma autenticação ou confirmação. Aparece como "código admin" mas é alcançável por qualquer cliente HTTP.
Impact: DoS trivial — qualquer agente externo pode zerar a base inteira; complementa o `/admin/query` como surface de risco.
Recommendation: Remover do código de produção ou proteger atrás de auth + flag de ambiente (`ENABLE_ADMIN_RESET=true` apenas em dev).

================================
Total: 15 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
