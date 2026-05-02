================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 + Flask-SQLAlchemy 3.1.1
Files:   9 analyzed | ~700 lines of code
Date:    2026-05-02

## Summary
CRITICAL: 3 | HIGH: 4 | MEDIUM: 5 | LOW: 4

## Findings

[CRITICAL] Hardcoded Credentials — SECRET_KEY
File: app.py:13
Description: SECRET_KEY definida como string literal `'super-secret-key-123'` no app.py versionado.
Impact: Credencial vaza em commits; impossível rotacionar sem alteração de código; comprometimento da assinatura de sessão Flask.
Recommendation: Mover para `config/settings.py` lendo `os.getenv("SECRET_KEY")` — ver Playbook §2. Adicionar `.env.example`.

[CRITICAL] Hardcoded Credentials — SMTP
File: services/notification_service.py:7-10
Description: `NotificationService.__init__` define `email_host`, `email_port`, `email_user='taskmanager@gmail.com'` e `email_password='senha123'` literais. Senha de SMTP em código versionado.
Impact: Vazamento da senha SMTP; risco de spam/phishing usando o domínio da aplicação se a senha for real.
Recommendation: Mover para variáveis de ambiente em `config/settings.py`; injetar configuração no construtor (`NotificationService(config)`) — ver Playbook §2 e §5.

[CRITICAL] Hash de senha com MD5 sem salt
File: models/user.py:27-32
Description: `set_password` armazena `hashlib.md5(pwd.encode()).hexdigest()` e `check_password` compara da mesma forma. MD5 é considerado quebrado para hashing de senha; sem salt, suscetível a rainbow tables; sem KDF (cost factor), suscetível a brute force.
Impact: Vazamento do banco expõe senhas em minutos via rainbow table de MD5; bypass de auth viável após dump.
Recommendation: Substituir por `bcrypt.hashpw` ou `passlib.hash.argon2`; adicionar `bcrypt`/`passlib` ao requirements; rotacionar todas as senhas existentes (forçar reset).

[HIGH] Senha (hash) exposta em respostas JSON
File: models/user.py:16-25 (to_dict), routes/user_routes.py:85-86 (POST /users), routes/user_routes.py:33-40 (GET /users/:id), routes/user_routes.py:208-211 (POST /login)
Description: `User.to_dict()` inclui o campo `password` (hash). Os endpoints `POST /users`, `GET /users/:id`, `PUT /users/:id` e `POST /login` retornam esse dict completo no body — vazando o hash MD5 da senha em todas as respostas que mexem com usuário.
Impact: Combinado com MD5 sem salt, qualquer requisição de leitura permite quebra offline da senha; usuário admin pode ler senhas de outros via API.
Recommendation: Remover `password` do `to_dict`; criar método separado `to_dict_safe` ou usar schema (marshmallow já está no requirements) que omite o campo. Atualizar todos os endpoints.

[HIGH] Business Logic em Routes
File: routes/task_routes.py:11-63 (get_tasks ~50 linhas), routes/report_routes.py:12-101 (summary_report ~90 linhas), routes/user_routes.py:42-90 (create_user)
Description: As rotas concentram regra de negócio: cálculo de overdue, hidratação manual de relacionamentos, validação de email com regex inline, cálculo de estatísticas iterando coleções. `summary_report` tem 90 linhas com 7 contadores + listagem de overdue + recent activity + user productivity.
Impact: Não existe camada de service/controller separada; testes precisam montar requests; duplicação inevitável (ver finding "Code Duplication").
Recommendation: Criar `controllers/task_controller.py`, `controllers/report_controller.py`, `controllers/user_controller.py`; rotas finos chamam o controller. Reaproveitar `Task.is_overdue()` (já existe no model, linha 50). Ver Playbook §4.

[HIGH] Deprecated API — datetime.utcnow()
File: models/task.py:15-16, 52; models/user.py:14; routes/task_routes.py:31, 72, 215, 285; routes/report_routes.py:35, 42-45, 71, 133; services/notification_service.py:35; utils/helpers.py:38
Description: 14 usos de `datetime.utcnow()`. Marcado como deprecated em Python 3.12+ — retorna naive datetime sem timezone info, fonte comum de bugs com timezone. Substituto recomendado: `datetime.now(timezone.utc)` (timezone-aware).
Impact: Warnings em Python 3.12+; quebra silenciosa em Python 3.14+ quando removido; comparações naïve vs aware levantam TypeError; datetimes salvos sem TZ ficam ambíguos quando o servidor mudar de timezone.
Recommendation: Substituir todos por `datetime.now(timezone.utc)` e ajustar default das colunas (`default=lambda: datetime.now(timezone.utc)`). Ver Playbook §9.

[HIGH] Sem Error Handling Centralizado
File: routes/task_routes.py:62, 137 (bare except), 155-154, 204-205, 222-223, 236-237; routes/user_routes.py:130-131, 149-150; routes/report_routes.py:186-187, 207-208, 222-223; utils/helpers.py:46-49, 88-89
Description: Múltiplas rotas usam `try/except` ad-hoc com `bare except:` (sem tipo) que captura até `KeyboardInterrupt`/`SystemExit` e mascaram bugs. Algumas rotas não fazem rollback consistente. Não há `@app.errorhandler` central no app.py.
Impact: Erros silenciosos em produção; impossível instrumentar logging consistente; bugs reais (ex.: `ValueError` num cálculo) viram 500 genérico sem stack capturado.
Recommendation: Definir `middlewares/error_handler.py` com `@app.errorhandler(Exception)` retornando JSON consistente; remover bare excepts; deixar exceções subirem. Ver Playbook §8.

[HIGH] Tight Coupling — NotificationService instanciado no módulo
File: services/notification_service.py:5-10
Description: `NotificationService.__init__` carrega config SMTP hardcoded e cria estado em memória `self.notifications = []`. Não há interface; nenhum consumidor pode mockar. (Aliás, atualmente nenhum código importa este service — é "código morto", mas se for usado terá problema imediato.)
Impact: Acoplamento direto a SMTP-Gmail; impossível usar serviço transacional (SES/Sendgrid) sem reescrever; `self.notifications` em memória vira um pseudo-cache global por instância.
Recommendation: Receber config no construtor (`NotificationService(host, port, user, password)`); definir interface `Notifier`; persistir notificações no banco em vez de in-memory. Ver Playbook §5.

[MEDIUM] N+1 Query
File: routes/task_routes.py:41-57 (loop em tasks busca user e category individualmente), routes/user_routes.py:10-25 (`task_count` via `len(u.tasks)` força lazy load por user), routes/report_routes.py:53-68 (tasks por user em loop)
Description: `get_tasks` itera as tasks e para cada uma chama `User.query.get(t.user_id)` e `Category.query.get(t.category_id)` — N+2N queries. `get_users` força carregamento da relação `tasks` via `len(u.tasks)` — N queries adicionais. `summary_report` itera users e busca tasks por user em loop separado.
Impact: Latência cresce linearmente; com 100 tasks vira 200+ queries por listagem. Em produção real degrada rápido.
Recommendation: Usar `joinedload(Task.user, Task.category)` em SQLAlchemy ou query com JOIN explícito. Para `task_count` use `.count()` agregado em query única. Ver Playbook §7.

[MEDIUM] Code Duplication — cálculo de "overdue"
File: models/task.py:50-60 (is_overdue), routes/task_routes.py:30-39, 71-80, 170-180, 285-287; routes/report_routes.py:34-43, 132-135
Description: A lógica `if due_date and due_date < utcnow() and status not in ('done','cancelled')` aparece em 7 lugares. Existe `Task.is_overdue()` no model — não é usado em nenhum desses lugares.
Impact: Bug fixes precisam ser replicados; deriva de comportamento (ex.: o report inclui dias atrasado, as rotas só boolean); quando alguém adicionar um quarto status terminal vai esquecer de atualizar todas as cópias.
Recommendation: Substituir todas as cópias por chamada a `task.is_overdue()`; centralizar a definição de "status terminal" em uma constante. Ver Playbook §10.

[MEDIUM] to_dict reimplementado em rota
File: models/task.py:23-36 (to_dict definido) vs routes/task_routes.py:18-28 (to_dict reimplementado manualmente)
Description: `Task.to_dict()` existe no model com a serialização correta, mas `get_tasks` reimplementa manualmente o mesmo dict (com pequenas variações na hidratação de relacionamentos), em vez de chamar o método existente.
Impact: Divergência futura quando o schema mudar; uma das duas implementações ficará desatualizada.
Recommendation: Usar `t.to_dict()` e estender com campos extras quando necessário (`{**t.to_dict(), 'overdue': ..., 'user_name': ...}`).

[MEDIUM] Missing Input Validation — datas
File: routes/task_routes.py:134-138, 200-205
Description: `due_date` é parseada com `datetime.strptime(date, '%Y-%m-%d')` em try/except amplo — apenas formato `YYYY-MM-DD` aceito (rejeita ISO com hora, formato BR, etc.). `utils/helpers.py:43-50` (`parse_date`) tenta múltiplos formatos mas não é usado pelas rotas.
Impact: UX inconsistente (cliente envia ISO 8601 padrão e leva 400); helper já existente é desperdiçado.
Recommendation: Usar `utils.helpers.parse_date` (com múltiplos formatos suportados) ou switchar para `datetime.fromisoformat`. Validar via marshmallow schema.

[MEDIUM] Service nunca usado / Dead Service
File: services/notification_service.py (todo o arquivo)
Description: O `NotificationService` define `notify_task_assigned` e `notify_task_overdue` mas nenhum lugar do código importa ou chama o serviço. Aparece como "código planejado" mas é dead code que mascara intenção.
Impact: Confusão sobre estado real do sistema; parece que notificação está implementada mas não está; aumenta tamanho do código sem valor.
Recommendation: Decidir entre integrar (chamar nos pontos certos: criação/atribuição de task, scheduler de overdue) ou remover. Sem decisão, marca como dead.

[LOW] Magic Strings duplicadas — status e roles
File: models/task.py:39, routes/task_routes.py:32, 73, 110, 173, 177, 286; routes/report_routes.py:36, 134; routes/user_routes.py:71, 120; utils/helpers.py:75, 110-116
Description: A lista `['pending', 'in_progress', 'done', 'cancelled']` aparece literalmente em 7+ lugares. Roles `['user', 'admin', 'manager']` em 2 rotas. `utils/helpers.py:110-116` tem `VALID_STATUSES` e `VALID_ROLES` definidos mas não importados pelas rotas.
Impact: Constantes existentes não aproveitadas; mudança em statuses/roles requer caçar todas as cópias.
Recommendation: Importar as constantes existentes (`from utils.helpers import VALID_STATUSES, VALID_ROLES`) ou movê-las para `config/constants.py` e usar consistentemente.

[LOW] Bad Variable Naming
File: routes/task_routes.py:16, 268, 283 (`t`); routes/user_routes.py:14, 37, 161 (`u`, `t`); routes/report_routes.py:33, 55, 119, 161 (`t`, `u`, `c`); routes/report_routes.py:24-28 (`p1, p2, p3, p4, p5`)
Description: Variáveis de uma letra dentro de loops com regra de negócio. `p1..p5` para contagem por prioridade exige consultar a tabela mental para entender (1=critical, 2=high, ...). `cat` em vez de `category` em outros pontos.
Impact: Legibilidade ruim em arquivos de 200+ linhas; tempo de leitura cresce com o tamanho do escopo.
Recommendation: `task`, `user`, `category` em vez de `t/u/c`. `priority_critical_count` em vez de `p1`, etc.

[LOW] Imports não utilizados
File: routes/task_routes.py:7 (`json, os, sys, time`); routes/user_routes.py:6 (`hashlib, json`); routes/report_routes.py:8 (`json`); utils/helpers.py:3-7 (`os, sys, math, hashlib`); app.py:7 (`os, sys, json`)
Description: Imports legados que poluem o topo dos arquivos sem nenhum uso real no código atual.
Impact: Confusão sobre dependências reais; ferramentas de análise (lint, deadcode) reclamam; aumenta tempo de leitura.
Recommendation: Remover imports não utilizados. Configurar `ruff`/`flake8` para checar isso continuamente no CI.

[LOW] Print como logging
File: routes/task_routes.py:149, 153, 219, 234; routes/user_routes.py:83, 89, 147; services/notification_service.py:21, 24
Description: Diagnóstico via `print(...)` em handlers e service. Mistura de português, formatação ad-hoc.
Impact: Sem nível de log; impossível silenciar em produção; não vai pra agregador estruturado.
Recommendation: Substituir por `logging.getLogger(__name__).info(...)`. Configurar logger uma vez em `app.py` ou `config/logging.py`.

================================
Total: 16 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
