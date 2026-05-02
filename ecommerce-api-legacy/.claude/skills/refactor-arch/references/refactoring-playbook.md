# Playbook de Refatoração — Fase 3

Cada seção corresponde a um padrão de transformação. O formato é fixo: **gatilho** (qual finding aciona), **antes** (código problemático), **depois** (código refatorado), **observações**.

A ordem das seções tem prioridade: comece pelas CRITICAL, depois HIGH, depois MEDIUM, depois LOW. A maioria dos findings de severidade alta resolve naturalmente vários findings menores no caminho.

---

## §1 — God Class / God Module → Separação por domínio

**Gatilho**: finding `[CRITICAL] God Class / God Module`.

### Antes
```python
# models.py — 350 linhas, 4 domínios
import sqlite3

class Produto:
    def listar_todos(self): ...
    def criar(self, dados): ...
    def validar_estoque(self): ...

class Usuario:
    def listar_todos(self): ...
    def autenticar(self, senha): ...

class Pedido:
    def listar_todos(self): ...
    def calcular_total(self): ...
    def aplicar_desconto(self): ...
    def enviar_email_confirmacao(self): ...

class ItemPedido:
    def adicionar(self, produto, qty): ...
```

### Depois
```python
# models/produto_model.py
class ProdutoModel:
    def listar_todos(self): ...
    def criar(self, dados): ...

# models/usuario_model.py
class UsuarioModel:
    def listar_todos(self): ...
    def autenticar(self, senha): ...

# models/pedido_model.py
class PedidoModel:
    def listar_todos(self): ...

# controllers/pedido_controller.py
class PedidoController:
    def __init__(self, pedido_model, produto_model, mailer):
        self.pedidos = pedido_model
        self.produtos = produto_model
        self.mailer = mailer

    def criar_pedido(self, dados):
        # validação, cálculo de total, aplicação de desconto, envio de email
        ...
```

**Observações**:
- Separe primeiro **por entidade** (cada model em seu arquivo).
- Regras que envolvem múltiplas entidades vão para o **controller** correspondente, não para o model.
- Side effects (envio de email, integração externa) ficam no controller — model não envia email.

---

## §2 — Hardcoded Credentials → Config + env vars

**Gatilho**: `[CRITICAL] Hardcoded Credentials`.

### Antes
```python
# app.py
SECRET_KEY = 'minha-chave-super-secreta-123'
DB_PASSWORD = 'admin123'
app.config['SECRET_KEY'] = SECRET_KEY
```

### Depois
```python
# config/settings.py
import os

class Settings:
    SECRET_KEY = os.getenv("SECRET_KEY")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DEBUG = os.getenv("DEBUG", "false").lower() == "true"

    @classmethod
    def validate(cls):
        missing = [k for k in ["SECRET_KEY", "DB_PASSWORD"] if not getattr(cls, k)]
        if missing:
            raise RuntimeError(f"Missing env vars: {missing}")

settings = Settings()
```

```bash
# .env.example (commit este; .env real fica em .gitignore)
SECRET_KEY=replace-me
DB_PASSWORD=replace-me
DEBUG=false
```

**Em Node.js**:
```js
// config/settings.js
require("dotenv").config();
module.exports = {
  secretKey: process.env.SECRET_KEY,
  dbPassword: process.env.DB_PASSWORD,
};
```

**Observações**:
- `.env` vai para `.gitignore`. `.env.example` é commitado.
- Não use o valor antigo como default — isso só esconde o problema.
- Validar presença na inicialização ajuda a falhar cedo.

---

## §3 — SQL Injection → Parameterized Queries

**Gatilho**: `[CRITICAL] SQL Injection`.

### Antes
```python
# models.py
def buscar_usuario(email):
    query = f"SELECT * FROM usuarios WHERE email = '{email}'"
    return db.execute(query).fetchone()
```

```js
// users.js
exports.findUser = (email) =>
  db.query("SELECT * FROM users WHERE email = '" + email + "'");
```

### Depois
```python
# models/usuario_model.py
def buscar_usuario(email):
    return db.execute(
        "SELECT * FROM usuarios WHERE email = ?",
        (email,)
    ).fetchone()
```

```js
// models/userModel.js
exports.findByEmail = (email) =>
  db.query("SELECT * FROM users WHERE email = ?", [email]);
```

**Observações**:
- Use placeholders do driver (`?` em SQLite/MySQL Python, `$1, $2` em Postgres, `?` em mysql2 Node).
- Nunca formate a query — o driver é responsável pelo binding seguro.
- Se um nome de tabela/coluna for dinâmico, valide contra uma allowlist; placeholders só funcionam para valores.

---

## §4 — Business Logic em Controllers → Extrair Controller layer

**Gatilho**: `[HIGH] Business Logic em Controllers / Routes`.

### Antes
```python
# routes.py
@app.route("/pedidos", methods=["POST"])
def criar_pedido():
    data = request.get_json()
    if not data.get("usuario_id") or not data.get("itens"):
        return jsonify({"error": "dados invalidos"}), 400

    total = 0
    for item in data["itens"]:
        produto = db.execute("SELECT preco FROM produtos WHERE id = ?", (item["produto_id"],)).fetchone()
        total += produto["preco"] * item["qty"]

    if total > 500:
        total *= 0.9  # desconto

    db.execute("INSERT INTO pedidos (usuario_id, total) VALUES (?, ?)", (data["usuario_id"], total))
    db.commit()
    enviar_email_confirmacao(data["usuario_id"], total)
    return jsonify({"total": total}), 201
```

### Depois
```python
# controllers/pedido_controller.py
class PedidoController:
    def __init__(self, pedido_model, produto_model, mailer):
        self.pedidos = pedido_model
        self.produtos = produto_model
        self.mailer = mailer

    def criar_pedido(self, usuario_id, itens):
        if not usuario_id or not itens:
            return {"status": "invalid"}

        total = sum(
            self.produtos.preco_de(item["produto_id"]) * item["qty"]
            for item in itens
        )
        if total > LIMITE_DESCONTO:
            total *= FATOR_DESCONTO

        pedido_id = self.pedidos.criar(usuario_id, total)
        self.mailer.confirmar_pedido(usuario_id, total)
        return {"status": "ok", "pedido_id": pedido_id, "total": total}

# views/pedido_routes.py
@pedido_bp.post("/pedidos")
def criar_pedido():
    data = request.get_json() or {}
    result = controller.criar_pedido(data.get("usuario_id"), data.get("itens", []))
    if result["status"] == "invalid":
        return jsonify({"error": "dados invalidos"}), 400
    return jsonify(result), 201
```

**Observações**:
- A rota agora tem ~5 linhas: parse, chama controller, traduz status.
- O controller é puro — pode ser testado sem subir Flask.
- Constantes (`LIMITE_DESCONTO`, `FATOR_DESCONTO`) saem para `config/constants.py`.

---

## §5 — Tight Coupling → Injeção via Construtor

**Gatilho**: `[HIGH] Tight Coupling / Sem DI`.

### Antes
```python
# controllers.py
import sqlite3

def autenticar(email, senha):
    conn = sqlite3.connect("app.db")
    user = conn.execute("SELECT * FROM usuarios WHERE email=?", (email,)).fetchone()
    return user and user["senha"] == hash(senha)
```

### Depois
```python
# controllers/auth_controller.py
class AuthController:
    def __init__(self, usuario_model, hasher):
        self.usuarios = usuario_model
        self.hasher = hasher

    def autenticar(self, email, senha):
        user = self.usuarios.buscar_por_email(email)
        return user is not None and self.hasher.verificar(senha, user["senha_hash"])

# app.py — composition root
auth_controller = AuthController(
    usuario_model=UsuarioModel(db_connection),
    hasher=BcryptHasher(),
)
```

**Observações**:
- Construtores recebem dependências; nada de `import sqlite3` no controller.
- Em testes, passa-se um fake/mock no lugar do model real.
- Em projetos grandes, considere um container DI (FastAPI tem nativo, Express tem awilix/typedi).

---

## §6 — Mutable Global State → Encapsular em Instância

**Gatilho**: `[HIGH] Mutable Global State`.

### Antes
```python
# storage.py
USERS = []
NEXT_ID = 1

def add_user(name):
    global NEXT_ID
    user = {"id": NEXT_ID, "name": name}
    USERS.append(user)
    NEXT_ID += 1
    return user
```

### Depois
```python
# models/user_model.py
class UserStore:
    def __init__(self):
        self._users = []
        self._next_id = 1

    def add(self, name: str) -> dict:
        user = {"id": self._next_id, "name": name}
        self._users.append(user)
        self._next_id += 1
        return user

    def list_all(self) -> list[dict]:
        return list(self._users)

# app.py
user_store = UserStore()  # único ponto onde o estado é instanciado
```

**Observações**:
- Estado encapsulado torna o ciclo de vida explícito.
- Em produção real, troque o `UserStore` por persistência em BD — a interface não muda.
- Workers múltiplos (gunicorn, pm2 cluster) tornam estado em memória **inconsistente** entre processos; sempre considere mover para BD/Redis.

---

## §7 — N+1 Query → JOIN ou Eager Loading

**Gatilho**: `[MEDIUM] N+1 Query`.

### Antes
```python
def listar_pedidos_com_usuario():
    pedidos = db.execute("SELECT * FROM pedidos").fetchall()
    resultado = []
    for p in pedidos:
        usuario = db.execute("SELECT * FROM usuarios WHERE id = ?", (p["usuario_id"],)).fetchone()
        resultado.append({"pedido": dict(p), "usuario": dict(usuario)})
    return resultado
```

### Depois
```python
def listar_pedidos_com_usuario():
    rows = db.execute("""
        SELECT
            p.id AS pedido_id, p.total, p.criado_em,
            u.id AS usuario_id, u.nome, u.email
        FROM pedidos p
        JOIN usuarios u ON u.id = p.usuario_id
    """).fetchall()
    return [
        {
            "pedido": {"id": r["pedido_id"], "total": r["total"], "criado_em": r["criado_em"]},
            "usuario": {"id": r["usuario_id"], "nome": r["nome"], "email": r["email"]},
        }
        for r in rows
    ]
```

**Em ORM (SQLAlchemy)**:
```python
# antes (N+1)
for pedido in session.query(Pedido).all():
    print(pedido.usuario.nome)

# depois (1 query)
from sqlalchemy.orm import joinedload
for pedido in session.query(Pedido).options(joinedload(Pedido.usuario)).all():
    print(pedido.usuario.nome)
```

**Em Mongoose**:
```js
// antes
const orders = await Order.find();
for (const order of orders) {
  order.user = await User.findById(order.userId); // N queries
}

// depois
const orders = await Order.find().populate("user");
```

**Observações**:
- Para listas grandes, prefira `JOIN` cru com SELECT explícito — você controla colunas e evita over-fetching.
- Se a relação é 1:N e cresce, considere paginação além do JOIN.

---

## §8 — Sem Error Handling → Middleware Centralizado

**Gatilho**: `[HIGH] Sem Error Handling Centralizado`.

### Antes (Flask)
```python
@app.route("/produto/<int:id>")
def get_produto(id):
    try:
        produto = db.execute(...).fetchone()
        if not produto:
            return jsonify({"error": "nao encontrado"}), 404
        return jsonify(dict(produto))
    except Exception as e:
        return jsonify({"error": str(e)}), 500   # vaza stack
```

### Depois (Flask)
```python
# middlewares/error_handler.py
from flask import jsonify
import logging

logger = logging.getLogger(__name__)

class NotFoundError(Exception):
    pass

def register_error_handlers(app):
    @app.errorhandler(NotFoundError)
    def not_found(e):
        return jsonify({"error": str(e)}), 404

    @app.errorhandler(Exception)
    def unhandled(e):
        logger.exception("Unhandled error")
        return jsonify({"error": "Internal server error"}), 500
```

```python
# views/produto_routes.py
@produto_bp.get("/produto/<int:id>")
def get_produto(id):
    return jsonify(controller.get_produto(id))   # exceções sobem; middleware trata
```

### Em Express
```js
// antes
app.get("/product/:id", (req, res) => {
  try { ... } catch (e) { res.status(500).json({ error: e.message }); }
});

// depois
// middlewares/errorHandler.js
class NotFoundError extends Error {}

module.exports = (err, req, res, next) => {
  if (err instanceof NotFoundError) return res.status(404).json({ error: err.message });
  console.error(err);
  res.status(500).json({ error: "Internal server error" });
};

// app.js
app.use("/", productRoutes);
app.use(errorHandler);   // SEMPRE depois das rotas
```

**Observações**:
- Defina classes de erro de domínio (`NotFoundError`, `ValidationError`) para evitar `if/else` longos.
- Em produção, **nunca** vaze stack/`str(e)` para o cliente.
- Middleware de erro do Express precisa dos 4 parâmetros (`err, req, res, next`) e ser registrado **por último**.

---

## §9 — Deprecated APIs → APIs Modernas

**Gatilho**: `[MEDIUM] Deprecated APIs`.

### Python — `datetime.utcnow()` (deprecated em Python 3.12+)
```python
# antes
from datetime import datetime
agora = datetime.utcnow()

# depois
from datetime import datetime, timezone
agora = datetime.now(timezone.utc)
```

### Python — `dict.has_key()` (removido em Python 3)
```python
# antes
if d.has_key("name"): ...

# depois
if "name" in d: ...
```

### Node — `new Buffer()` (deprecated)
```js
// antes
const buf = new Buffer(data);

// depois (string em base64)
const buf = Buffer.from(data, "base64");

// depois (alocar tamanho)
const buf = Buffer.alloc(1024);
```

### Express — `body-parser` standalone (Express 4.16+)
```js
// antes
const bodyParser = require("body-parser");
app.use(bodyParser.json());

// depois (built-in no Express)
app.use(express.json());
app.use(express.urlencoded({ extended: true }));
```

### Node — `request` (npm, abandonado)
```js
// antes
const request = require("request");
request("https://api.example.com", (err, res, body) => { ... });

// depois (fetch nativo a partir de Node 18)
const res = await fetch("https://api.example.com");
const body = await res.json();
```

**Observações**:
- Remova a dependência abandonada do `package.json`/`requirements.txt`.
- Quando substituir por uma API com semântica diferente (ex.: `request` → `fetch`), atualize **todos** os call sites na mesma passada.

---

## §10 — Magic Numbers → Constantes Nomeadas

**Gatilho**: `[LOW] Magic Numbers`.

### Antes
```python
def calcular_frete(peso):
    if peso > 30:
        return peso * 5.5 + 12
    return peso * 3.0
```

### Depois
```python
# config/constants.py
PESO_LIMITE_FRETE_PESADO_KG = 30
TAXA_FRETE_PESADO_POR_KG = 5.5
TAXA_FIXA_FRETE_PESADO = 12
TAXA_FRETE_LEVE_POR_KG = 3.0

# controllers/frete_controller.py
from config.constants import (
    PESO_LIMITE_FRETE_PESADO_KG,
    TAXA_FRETE_PESADO_POR_KG,
    TAXA_FIXA_FRETE_PESADO,
    TAXA_FRETE_LEVE_POR_KG,
)

def calcular_frete(peso_kg: float) -> float:
    if peso_kg > PESO_LIMITE_FRETE_PESADO_KG:
        return peso_kg * TAXA_FRETE_PESADO_POR_KG + TAXA_FIXA_FRETE_PESADO
    return peso_kg * TAXA_FRETE_LEVE_POR_KG
```

**Observações**:
- O nome da constante precisa carregar **unidade** quando relevante (`_KG`, `_MS`, `_BYTES`).
- Não exagere: `0`, `1`, `-1` quase sempre estão OK como literais.
- Constantes que pertencem a um único módulo podem ficar no topo dele em vez de `config/constants.py`.

---

## Apêndice — Ordem prática de execução da Fase 3

Para minimizar churn e facilitar a validação:

1. **Criar `config/`** com env vars e settings — fixa o §2 cedo, todo resto pode importar.
2. **Criar `models/`** quebrando a God Class em entidades — §1 + §3 (parameterized queries) ao mesmo tempo.
3. **Criar `controllers/`** movendo regra de negócio para fora das rotas — §4 + §5 + §6 + §10 (constantes nascem aqui).
4. **Criar `views/` ou `routes/`** finas, só wiring — §7 (otimizar queries) pode entrar nesta passada se a rota afetada já está sendo movida.
5. **Criar `middlewares/error_handler`** — §8.
6. **Substituir APIs deprecated** — §9, em arrasto pelos arquivos tocados.
7. **Reescrever `app.py`/`app.js`** como composition root puro.
8. **Apagar arquivos legados** (God class antiga, controllers antigos).
9. **Validar**: rodar a aplicação, chamar endpoints, comparar respostas com a versão original.

A cada passo, rode o app rapidamente — falhar cedo evita refatoração em cascata sobre código quebrado.
