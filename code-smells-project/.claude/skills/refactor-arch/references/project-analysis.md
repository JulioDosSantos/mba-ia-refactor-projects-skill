# Project Analysis — Heurísticas da Fase 1

Este arquivo descreve como inferir, **a partir do código e dos manifestos**, as informações que entram no resumo da Fase 1: linguagem, framework, dependências, banco, domínio, arquitetura, contagem de arquivos e tabelas.

A regra geral: **prefira evidência direta a suposição**. Manifestos (`requirements.txt`, `package.json`, `go.mod`, `Gemfile`, `composer.json`) são a fonte primária. Código-fonte é a secundária. Nomes de pasta sozinhos não bastam (uma pasta `models/` vazia não significa que existem models).

## 1. Linguagem dominante

Conte arquivos de código por extensão (ignore `node_modules/`, `.venv/`, `.git/`, `__pycache__/`, `dist/`, `build/`, `coverage/`):

| Extensão | Linguagem |
|----------|-----------|
| `.py` | Python |
| `.js` / `.mjs` / `.cjs` | JavaScript (Node.js) |
| `.ts` / `.tsx` | TypeScript |
| `.go` | Go |
| `.rb` | Ruby |
| `.java` / `.kt` | Java / Kotlin |
| `.php` | PHP |
| `.cs` | C# |

A linguagem dominante é a com maior número de arquivos de código-fonte (não conte testes, configs ou JSON). Se houver empate, use o manifesto do projeto como desempate.

## 2. Framework e versão

Olhe primeiro o manifesto, depois imports do código.

### Python (via `requirements.txt`, `pyproject.toml`, `Pipfile`)

| Dependência | Framework |
|-------------|-----------|
| `flask` | Flask |
| `fastapi` | FastAPI |
| `django` | Django |
| `bottle` | Bottle |
| `tornado` | Tornado |
| `aiohttp` | aiohttp |

Confirme com `from flask import ...` / `from fastapi import ...` em ao menos um arquivo. A versão sai da string do manifesto (`flask==3.1.1` → `Flask 3.1.1`). Se não houver versão pinada, inspecione `flask --version` ou apenas reporte o nome.

### Node.js (via `package.json` em `dependencies`)

| Dependência | Framework |
|-------------|-----------|
| `express` | Express |
| `koa` | Koa |
| `fastify` | Fastify |
| `@nestjs/core` | NestJS |
| `next` | Next.js |
| `hapi` ou `@hapi/hapi` | Hapi |

Confirme com `require('express')` ou `import ... from 'express'` no código.

### Outros

- Go: imports `gin-gonic/gin`, `gorilla/mux`, `labstack/echo`, `net/http` puro.
- Ruby: `Gemfile` com `rails`, `sinatra`, `roda`.

Se não der para identificar com confiança, escreva `unknown` no resumo da Fase 1.

## 3. Dependências relevantes

Liste no resumo apenas dependências que **mudam decisões da auditoria/refatoração**:

- ORMs: `sqlalchemy`, `peewee`, `sequelize`, `prisma`, `typeorm`, `mongoose`, `gorm`.
- Drivers de BD: `psycopg2`, `pymysql`, `mysql-connector`, `sqlite3` (built-in), `pg`, `mysql2`, `redis`.
- CORS / segurança: `flask-cors`, `cors`, `helmet`.
- Validação: `marshmallow`, `pydantic`, `joi`, `zod`, `class-validator`.
- Auth: `flask-login`, `passport`, `pyjwt`, `jsonwebtoken`.

Não polua o resumo com tudo do manifesto — só o que importa para a auditoria.

## 4. Banco de dados e tabelas

### Detectando o tipo de banco

Olhe imports e strings de conexão:

- `import sqlite3` ou `sqlite:///` → SQLite.
- `psycopg2` / `postgresql://` → Postgres.
- `pymysql` / `mysql://` → MySQL.
- `mongoose` ou `MongoClient` → MongoDB.
- Nenhum dos acima e sem `db.execute` no código → provável "sem banco" (memória, JSON em disco).

### Extraindo nomes de tabelas/coleções

Procure (qualquer uma das fontes basta):

1. **DDL**: `CREATE TABLE <nome>` em arquivos `.sql` ou em strings dentro do código.
2. **ORM SQLAlchemy**: classes com `__tablename__ = '<nome>'` ou herança de `db.Model`.
3. **ORM Sequelize/Mongoose**: `sequelize.define('<nome>', ...)`, `mongoose.model('<nome>', ...)`.
4. **Queries cruas**: regex sobre strings procurando `FROM\s+(\w+)`, `INTO\s+(\w+)`, `UPDATE\s+(\w+)`. Deduplique e remova ruído (ex.: `FROM` em comentários).

Se nada for encontrado, registre `none` ou `in-memory`.

## 5. Domínio da aplicação

Inferência baseada no vocabulário do código. Olhe nomes de:

- Models / classes / tabelas
- Rotas / endpoints
- Funções principais

Mapeie para um domínio em uma frase curta. Exemplos:

| Vocabulário | Domínio inferido |
|-------------|------------------|
| `produto`, `pedido`, `usuario`, `carrinho`, `checkout` | E-commerce API (produtos, pedidos, usuários) |
| `task`, `category`, `due_date`, `assignee` | Task Manager API |
| `course`, `lesson`, `student`, `enrollment` | LMS (Learning Management System) |
| `post`, `comment`, `author`, `tag` | Blog / CMS |
| `order`, `invoice`, `payment`, `customer` | Billing / Faturamento |

Se há vocabulários misturados (raro mas acontece), descreva ambos: "E-commerce API com módulo embrionário de relatórios".

## 6. Arquitetura atual

Classifique em uma das categorias abaixo, com base no que **realmente** existe (não no que as pastas sugerem):

### Monolítica plana (sem camadas)
- Tudo em poucos arquivos na raiz (`app.py` + `controllers.py` + `models.py` + `database.py`, ou `app.js` + `manager.js`).
- Um único arquivo grande (>300 linhas) concentrando rotas, regra de negócio e acesso a dados.
- Descreva como: `Monolítica — tudo em N arquivos, sem separação de camadas`.

### Layered parcial
- Existem pastas (`models/`, `routes/`, `services/`), mas:
  - Routes contêm regra de negócio.
  - Não há camada de controllers separada.
  - Acesso a dados misturado com lógica de negócio.
- Descreva como: `Layered parcial — separa <camadas existentes> mas <o que falta>`.

### MVC ou similar bem definido
- Models, views/routes e controllers em pastas próprias.
- Cada arquivo tem uma responsabilidade clara.
- Composition root enxuto.
- Descreva como: `MVC` (e a Fase 2 provavelmente terá menos findings).

## 7. Contagem de arquivos

`Source files` no resumo é o número de **arquivos da linguagem dominante** que contêm código de aplicação — exclua:

- Testes (`tests/`, `*_test.py`, `*.spec.js`)
- Migrations
- Configs (`config.json`, `.env.example`)
- Manifestos (`requirements.txt`, `package.json`)
- Seeds, fixtures, dados de exemplo

A ideia é mostrar o tamanho da superfície sob refatoração.

## 8. Ignore lists

Sempre exclua, em qualquer linguagem:

```
node_modules/
.venv/ venv/ env/
__pycache__/
.git/
dist/ build/ out/
coverage/ .coverage
.pytest_cache/ .mypy_cache/
.idea/ .vscode/
*.pyc *.pyo
.DS_Store
```

Estes não fazem parte da arquitetura e poluem qualquer contagem.
