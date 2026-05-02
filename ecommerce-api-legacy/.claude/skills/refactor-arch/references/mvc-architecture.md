# Guidelines de Arquitetura MVC — Alvo da Fase 3

Esta é a **estrutura-alvo** que a refatoração deve produzir, com regras claras para cada camada. As regras são genéricas (servem para Python, Node.js, Go, etc.); a seção final mostra como concretizá-las em Python/Flask e Node.js/Express.

## Princípios

1. **Separação de responsabilidades**: cada camada faz uma coisa.
2. **Dependência aponta para baixo**: Views → Controllers → Models. Models não conhecem Controllers; Controllers não conhecem o framework HTTP (idealmente).
3. **Composition root é fino**: o `app.py`/`app.js` só conecta as peças — não contém regra de negócio.
4. **Sem hardcoded**: tudo configurável vai para `config/`, lendo de variáveis de ambiente.
5. **Erros são tratados em um lugar**: middleware/handler centralizado.

## As camadas

### Models — `models/`
**Função**: representar entidades e expor acesso a dados.

**Pode**:
- Definir schemas/classes de entidade.
- Encapsular queries específicas daquela entidade (`ProductModel.find_by_id`, `UserModel.list_active`).
- Normalizar/serializar para dict/JSON.

**Não pode**:
- Conhecer HTTP (request, response, status codes).
- Implementar regra de negócio que envolve múltiplas entidades (isso é controller).
- Fazer side effects globais na importação (sem `print`, sem conexão a recurso externo no top-level).

**Convenção de nome**: 1 arquivo por entidade — `product_model.py`, `user_model.py`, `order_model.py`.

### Views / Routes — `views/` ou `routes/`
**Função**: mapear URLs → controllers. **Apenas wiring HTTP**.

**Pode**:
- Registrar rotas (`@app.route`, `router.get`).
- Extrair input do request (params, body, headers).
- Chamar o controller correspondente.
- Formatar a resposta (status code, JSON).

**Não pode**:
- Conter regra de negócio.
- Acessar banco diretamente.
- Ter mais que ~10 linhas por handler (se está crescendo, a lógica vazou para a rota).

**Convenção de nome**: agrupar rotas por recurso — `product_routes.py`, `user_routes.py`. Em projetos pequenos, um único `routes.py` é aceitável.

### Controllers — `controllers/`
**Função**: orquestrar regra de negócio. É **a camada mais importante** desta refatoração — é nela que vai 90% da lógica que estava sumindo nas rotas/God classes.

**Pode**:
- Validar input.
- Chamar 1+ models.
- Aplicar regras de negócio (cálculos, decisões, transformações).
- Decidir o status code lógico do resultado (`{"status": "not_found"}` → o route traduz para 404).

**Não pode**:
- Acessar `request`/`response` diretamente (recebe dados parseados como argumento).
- Fazer SQL inline (usa o model).
- Conhecer a tecnologia HTTP.

**Convenção de nome**: 1 arquivo por agregado de funcionalidade — `product_controller.py`, `checkout_controller.py`.

> **Nota sobre "service" vs "controller"**: em muitas codebases reais, "service" é o nome dado ao que aqui chamamos de "controller" (e "controller" é só o handler HTTP). A nomenclatura MVC clássica que adotamos aqui difere, mas o conteúdo é o mesmo: **a camada de orquestração de regra de negócio**. Se o projeto-alvo já usa "service", mantenha esse nome para reduzir churn — só garanta que a camada exista e a regra esteja nela, não nas rotas.

### Config — `config/`
**Função**: centralizar configuração.

**Conteúdo típico**:
- `settings.py` / `settings.js`: lê variáveis de ambiente, expõe constantes (`DATABASE_URL`, `SECRET_KEY`, `DEBUG`).
- Valores default seguros (não usar valores reais como default).
- `.env.example` na raiz do projeto, listando as variáveis requeridas (sem valores reais).

**Regra**: nenhum valor sensível literal no código. Tudo vem de `os.getenv` / `process.env`.

### Middlewares — `middlewares/`
**Função**: cross-cutting concerns.

**Conteúdo típico**:
- `error_handler`: captura exceções, retorna JSON consistente.
- `auth`: valida token, popula request.user.
- `cors`, `logging`, `request_id`.

**Regra**: middlewares são puros — recebem request/response, decidem se passam ou interrompem, e não têm regra de negócio.

### Composition Root — `app.py` / `app.js`
**Função**: ponto de entrada. **Só conecta as peças.**

**Conteúdo típico**:
1. Importa config.
2. Cria app/server.
3. Registra middlewares.
4. Registra blueprints/routers.
5. Inicia o servidor (em dev) ou expõe `app` para WSGI/ASGI.

**Regra**: nada de `@app.route` direto, nada de regra de negócio. Se o composition root passa de ~50 linhas, há vazamento.

## Estrutura de diretórios alvo

```
src/                        ← (em Python pode ficar na raiz, sem src/)
├── config/
│   ├── __init__.py
│   └── settings.py
├── models/
│   ├── __init__.py
│   ├── product_model.py
│   └── user_model.py
├── views/                  ← ou routes/
│   ├── __init__.py
│   └── product_routes.py
├── controllers/
│   ├── __init__.py
│   └── product_controller.py
├── middlewares/
│   ├── __init__.py
│   └── error_handler.py
└── app.py                  ← composition root
```

> **Pasta `src/` opcional em Python**: muitos projetos Python idiomáticos não usam `src/` e colocam os pacotes na raiz. Em Node.js, `src/` é convenção dominante. Adapte ao idioma do projeto. O importante é que as **camadas existam como pastas separadas** — não importa se estão sob `src/` ou na raiz.

## Concretizando em Python/Flask

```python
# config/settings.py
import os

class Settings:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-not-for-prod")
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///app.db")
    DEBUG = os.getenv("DEBUG", "false").lower() == "true"

settings = Settings()
```

```python
# models/product_model.py
from database import get_connection

class ProductModel:
    @staticmethod
    def find_by_id(product_id: int):
        conn = get_connection()
        cur = conn.execute("SELECT * FROM produtos WHERE id = ?", (product_id,))
        row = cur.fetchone()
        return dict(row) if row else None
```

```python
# controllers/product_controller.py
from models.product_model import ProductModel

class ProductController:
    def get_product(self, product_id: int):
        product = ProductModel.find_by_id(product_id)
        if not product:
            return {"status": "not_found"}
        return {"status": "ok", "data": product}
```

```python
# views/product_routes.py
from flask import Blueprint, jsonify
from controllers.product_controller import ProductController

product_bp = Blueprint("products", __name__)
controller = ProductController()

@product_bp.get("/products/<int:product_id>")
def get_product(product_id):
    result = controller.get_product(product_id)
    if result["status"] == "not_found":
        return jsonify({"error": "Product not found"}), 404
    return jsonify(result["data"]), 200
```

```python
# middlewares/error_handler.py
from flask import jsonify

def register_error_handlers(app):
    @app.errorhandler(Exception)
    def handle(e):
        app.logger.exception("Unhandled error")
        return jsonify({"error": "Internal server error"}), 500
```

```python
# app.py — composition root
from flask import Flask
from config.settings import settings
from views.product_routes import product_bp
from middlewares.error_handler import register_error_handlers

def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = settings.SECRET_KEY
    register_error_handlers(app)
    app.register_blueprint(product_bp)
    return app

if __name__ == "__main__":
    create_app().run(debug=settings.DEBUG)
```

## Concretizando em Node.js/Express

```js
// config/settings.js
require("dotenv").config();

module.exports = {
  port: parseInt(process.env.PORT || "3000", 10),
  databaseUrl: process.env.DATABASE_URL || "sqlite::memory:",
  secretKey: process.env.SECRET_KEY || "dev-only",
};
```

```js
// models/productModel.js
const db = require("../database");

exports.findById = async (id) => {
  const rows = await db.query("SELECT * FROM products WHERE id = ?", [id]);
  return rows[0] || null;
};
```

```js
// controllers/productController.js
const ProductModel = require("../models/productModel");

exports.getProduct = async (id) => {
  const product = await ProductModel.findById(id);
  if (!product) return { status: "not_found" };
  return { status: "ok", data: product };
};
```

```js
// routes/productRoutes.js
const router = require("express").Router();
const controller = require("../controllers/productController");

router.get("/products/:id", async (req, res, next) => {
  try {
    const result = await controller.getProduct(parseInt(req.params.id, 10));
    if (result.status === "not_found") return res.status(404).json({ error: "Not found" });
    res.json(result.data);
  } catch (e) {
    next(e);
  }
});

module.exports = router;
```

```js
// middlewares/errorHandler.js
module.exports = (err, req, res, next) => {
  console.error(err);
  res.status(500).json({ error: "Internal server error" });
};
```

```js
// app.js — composition root
const express = require("express");
const settings = require("./config/settings");
const productRoutes = require("./routes/productRoutes");
const errorHandler = require("./middlewares/errorHandler");

const app = express();
app.use(express.json());
app.use("/", productRoutes);
app.use(errorHandler);   // sempre por último

app.listen(settings.port, () => console.log(`Listening on ${settings.port}`));

module.exports = app;
```

## Checklist da estrutura final

Antes de declarar Fase 3 completa:

- [ ] Pasta `config/` criada e SECRET/DB_URL lidos de env vars.
- [ ] Pasta `models/` com 1 arquivo por entidade do domínio.
- [ ] Pasta `views/` ou `routes/` apenas com wiring HTTP.
- [ ] Pasta `controllers/` (ou `services/`) com a regra de negócio.
- [ ] Pasta `middlewares/` com pelo menos um error handler centralizado.
- [ ] `app.py` / `app.js` reduzido a composition root.
- [ ] Arquivos legados (God classes, controllers antigos) removidos.
- [ ] Nenhum import circular (Models não importam Controllers).
- [ ] `.env.example` listando variáveis necessárias.
