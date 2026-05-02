================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   Node.js + Express 4.18.2
Files:   3 analyzed | ~210 lines of code
Date:    2026-05-02

## Summary
CRITICAL: 5 | HIGH: 4 | MEDIUM: 3 | LOW: 3

## Findings

[CRITICAL] God Class
File: src/AppManager.js:4-141
Description: Classe `AppManager` instancia conexão SQLite, cria schema, popula seeds, registra rotas (`POST /api/checkout`, `GET /api/admin/financial-report`, `DELETE /api/users/:id`), processa pagamento via gateway, calcula relatório financeiro e deleta usuários. Mistura DB driver, controller HTTP, gateway de pagamento, hashing de senha, auditoria e construção de relatório — todas as 4 camadas em uma classe.
Impact: Zero testabilidade isolada; mudança em qualquer responsabilidade quebra as outras; impossível trocar gateway, banco ou estratégia de hash sem reescrever a classe.
Recommendation: Separar em models por domínio (User, Course, Enrollment, Payment), controllers por fluxo (CheckoutController, ReportController, UserController) e routes finos — ver Playbook §1 e §4.

[CRITICAL] Hardcoded Credentials de produção
File: src/utils.js:1-7
Description: O objeto `config` exporta `dbUser: "admin_master"`, `dbPass: "senha_super_secreta_prod_123"`, `paymentGatewayKey: "pk_live_1234567890abcdef"`, `smtpUser: "no-reply@fullcycle.com.br"`. Comentário "produção" no nome da variável evidencia que não são placeholders.
Impact: Vazamento ativo em commits versionados; chave de gateway de pagamento em produção comprometida; impossível rotacionar sem redeploy.
Recommendation: Mover para variáveis de ambiente lidas em `config/settings.js` via `process.env`; criar `.env.example` listando os nomes; adicionar `.env` ao `.gitignore` — ver Playbook §2.

[CRITICAL] Hash de senha caseiro fraco
File: src/utils.js:17-23, src/AppManager.js:68
Description: Função `badCrypto(pwd)` cria "hash" concatenando substrings de `Buffer.from(pwd).toString('base64').substring(0, 2)` em loop de 10000 iterações e retorna `hash.substring(0, 10)`. Resultado é 10 caracteres derivados deterministicamente dos 2 primeiros bytes da senha — completamente reversível e altamente colidível. Usada em checkout para criar usuários (AppManager.js:68).
Impact: Senhas dos usuários da aplicação efetivamente em texto puro; bypass de auth trivial; vazamento massivo de credenciais.
Recommendation: Substituir por `bcrypt.hash(password, 10)` (lib `bcrypt` ou `argon2`); migrar usuários existentes via reset forçado de senha.

[CRITICAL] Vazamento de dados sensíveis em logs
File: src/AppManager.js:45
Description: `console.log(\`Processando cartão ${cc} na chave ${config.paymentGatewayKey}\`)` imprime o número completo do cartão de crédito do usuário e a chave secreta do gateway de pagamento no stdout do processo a cada checkout.
Impact: Violação severa de PCI-DSS; logs em produção contêm PAN (Primary Account Number) — qualquer pessoa com acesso a logs (ELK, CloudWatch, sysadmin) tem acesso aos cartões dos clientes.
Recommendation: Remover o log; nunca logar PAN. Se necessário log para debug, use os 4 últimos dígitos com mascaramento (`**** **** **** 4444`).

[CRITICAL] Transação financeira sem atomicidade
File: src/AppManager.js:37-76
Description: Endpoint `POST /api/checkout` faz inserts encadeados em `users` → `enrollments` → `payments` → `audit_logs` via callbacks aninhados, sem transação SQL (`BEGIN/COMMIT/ROLLBACK`). Falha entre passos deixa o banco em estado inconsistente: matrícula sem pagamento, pagamento sem matrícula, ou usuário criado sem matrícula efetivada.
Impact: Inconsistência em runtime sob falha de qualquer query intermediária; auditoria interna falha; reconciliação manual inviável em escala.
Recommendation: Envolver em transação explícita (`db.run("BEGIN")` ... `db.run("COMMIT")`/`ROLLBACK`); idealmente usar uma camada de unit-of-work no controller — ver Playbook §4 e §8.

[HIGH] Mutable Global State
File: src/utils.js:9-10
Description: `let globalCache = {}` e `let totalRevenue = 0` no escopo do módulo, exportados e mutados em runtime (`globalCache[key] = data` em `logAndCache`).
Impact: Em modo cluster (pm2/multi-worker), cada worker tem cópia diferente — cache inconsistente, counters divergentes; sem persistência sobrevive restart; race conditions em leitura/escrita.
Recommendation: Encapsular cache em uma classe ou usar Redis/cache externo; remover `totalRevenue` (não é usado em lugar nenhum — dead code) — ver Playbook §6.

[HIGH] Callback Hell em controller crítico
File: src/AppManager.js:80-129 (financial-report) e 37-76 (checkout)
Description: Endpoint de relatório aninha 4 níveis de callbacks (cursos → matrículas → user → payment) com contadores manuais `coursesPending`/`enrPending` para detectar "todos terminaram". Endpoint de checkout aninha 3 níveis. Sem `Promise`/`async-await`.
Impact: Fluxo difícil de seguir; error handling inconsistente (ifs diferentes em cada nível); impossível usar `try/catch`; muito frágil a regressões.
Recommendation: Reescrever com `async/await` usando `util.promisify(db.run/get/all)` ou `sqlite3.Database` em modo async; mover lógica para o ReportController — ver Playbook §4.

[HIGH] Sem Error Handling Centralizado
File: toda a aplicação — não há `app.use((err, req, res, next) => ...)`
Description: Express está sem middleware de erro. Cada callback faz `res.status(500).send("Erro DB")` ad-hoc; muitos paths simplesmente não tratam (ex.: AppManager.js:135 — `db.run("DELETE...", (err) => res.send(...))` ignora `err`). Nenhum log estruturado.
Impact: Erros engolidos silenciosamente; UX inconsistente; sem observabilidade quando algo dá errado em produção.
Recommendation: Adicionar middleware `errorHandler` registrado por último em `app.js`; `next(err)` nos handlers — ver Playbook §8.

[HIGH] "Validação" de pagamento por prefixo do cartão
File: src/AppManager.js:46
Description: `let status = cc.startsWith("4") ? "PAID" : "DENIED"` — um placeholder de "validação" que faz lógica de negócio depender do prefixo da bandeira (Visa começa com 4). Confunde comportamento de mock com regra real.
Impact: Lógica de negócio acidentalmente acoplada a um detalhe de mock; cartão Mastercard real seria recusado; teste e produção divergem; surpresa do leitor.
Recommendation: Extrair para um `PaymentGateway` injetável (mock em dev, real em prod) com interface `charge(cc, amount): {status}`; controller depende da interface — ver Playbook §5.

[MEDIUM] Missing Input Validation
File: src/AppManager.js:29-35
Description: Checkout aceita `req.body.usr/eml/c_id/cc` com apenas `if (!u || !e || !cid || !cc)`. Nenhuma validação de formato (email, número de cartão), tipo (`c_id` deveria ser inteiro), comprimento, ou range. `pwd` é opcional com fallback `"123456"` (linha 68).
Impact: 500s aleatórios com payload malformado; criação acidental de usuários com senha default `"123456"` quando o cliente esquece o campo.
Recommendation: Validar com `joi`/`zod` ou checagens explícitas no controller; tornar `pwd` obrigatório.

[MEDIUM] Delete sem cascade — dados órfãos
File: src/AppManager.js:131-137
Description: `DELETE /api/users/:id` apaga apenas o registro de `users`, deixando `enrollments`, `payments` e `audit_logs` órfãos referenciando user_id inexistente. O próprio response admite o problema: `"Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco."`
Impact: Quebra de integridade referencial; relatórios financeiros mostrando dados de usuários inexistentes; impossível auditar histórico real.
Recommendation: Adicionar `ON DELETE CASCADE` nas FKs ou implementar deleção transacional encadeada no controller. Considerar soft-delete (`active=0`) preservando histórico.

[MEDIUM] Inconsistência de naming entre contrato HTTP e domínio
File: src/AppManager.js:29-33 vs 50, 89, 102
Description: Contrato HTTP usa aliases curtos (`usr`, `eml`, `pwd`, `c_id`, `card`) que não casam com o domínio interno (`name`, `email`, `password`, `course_id`). Sem motivo aparente — não há economia real de bytes em request bodies de API REST.
Impact: Cada handler refaz mapping verbose; documentação confusa; tooling automático (OpenAPI) sofre.
Recommendation: Alinhar contrato HTTP com nomes do domínio (`name`, `email`, `password`, `course_id`, `card_number`) e atualizar o `api.http` correspondente.

[LOW] Magic Numbers
File: src/utils.js:19-22, src/AppManager.js:46
Description: Loop de `10000` iterações em `badCrypto`, `substring(0, 2)` e `substring(0, 10)` sem constantes nomeadas. Prefixo `"4"` para Visa em AppManager.js:46.
Impact: Impossível entender intenção sem ler o código todo; mudar tamanho do hash exige caçar números; baixa documentação implícita.
Recommendation: Extrair para constantes em `config/constants.js`: `BCRYPT_ROUNDS`, `VISA_PAN_PREFIX`, etc.

[LOW] Bad Variable Naming
File: src/AppManager.js:29-33 (`u, e, p, cid, cc`), 96-97, 117-120 (`coursesPending, enrPending`)
Description: Nomes de uma letra (`u`, `e`, `p`) em escopo de função handler de 50+ linhas; controle de fluxo via contadores com nomes ambíguos (`coursesPending` é "número de cursos pendentes de processamento", não "lista de cursos pendentes").
Impact: Legibilidade ruim em código que já é difícil; rastrear `e` (que é "email", não `Error`) ou `p` (que é "password", confundível com pagamento) leva tempo.
Recommendation: `username`, `email`, `password`, `courseId`, `cardNumber`; renomear `coursesPending` → `remainingCourses` ou similar.

[LOW] Dead Code — exports não utilizados
File: src/utils.js:25
Description: `module.exports = { config, logAndCache, badCrypto, globalCache, totalRevenue }` — `globalCache` e `totalRevenue` são exportados mas nenhum consumidor os importa por nome (`AppManager.js` importa `{ config, logAndCache, badCrypto, totalRevenue }` mas `totalRevenue` não é usado em nenhum lugar).
Impact: Confusão sobre intenção (parece "tem uso planejado"); aumenta superfície de mudança; pode mascarar refatoração real.
Recommendation: Remover `globalCache` e `totalRevenue` dos exports e do código quando o cache for migrado.

================================
Total: 15 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
