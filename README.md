# SmartShop AI

SmartShop AI is an academic electronics shopping assistant with a catalog, recommendations, comparison, and a store operations area. A store owner can add and update products, control stock, record sales, manage cash-on-delivery orders, and track delivery status and carrier references. Customers can place cash-on-delivery orders for products explicitly enabled for sale. The app does not process card payments or connect to a carrier's live tracking API.

## Technology stack

- Frontend: React, TypeScript, Vite, Tailwind CSS, Axios, Lucide React, React Router
- Backend: Python, FastAPI, Pydantic Settings, SQLAlchemy 2, LangChain Core, Uvicorn
- Database: PostgreSQL 16, psycopg 3
- Optional grounded text generation: Gemini or OpenAI (server-side API keys); deterministic catalog-grounded responses work without keys
- Optional live seller prices: localized Google results through SerpApi, filtered by product identity, requested variant, and stated MAD prices

## Structure

```text
frontend/                 React + TypeScript client
  src/components/         Shared product cards and grids
  src/lib/                API client and formatting helpers
  src/pages/               Home, catalog, product, assistant, recommendations, saved items, compare, basket, store manager
backend/
  app/api/                 Health, catalog, and assistant routes
  app/core/                Environment-backed configuration
  app/database/            SQLAlchemy engine, session, and Base
  app/models/              Product, category, and order ORM models
  app/schemas/             API request and response schemas
  app/services/            Catalog retrieval, recommendations, and stock-aware order creation
  app/ai/                  Provider clients and grounded assistant pipeline
  tests/                   Backend unit and API tests
  migrations/              Alembic schema revisions
  seed/                    Insert-only sample catalog loader
  main.py                  FastAPI entry point
docs/                      Project documentation space
.env.example               Local configuration template
docker-compose.yml          PostgreSQL service
```

## Requirements

- Python 3.11 or newer
- Node.js 20 or newer and npm
- Docker Desktop with Docker Compose

## Local setup (PowerShell)

From the repository root, make a local environment file and replace `change-me` with a private password. The `.env` file is ignored by Git.

```powershell
Copy-Item .env.example .env
```

The supplied development ports are PostgreSQL `5433`, API `8013`, and Vite `5175`, chosen because this setup machine already has a service on API port `8012`. Change the Compose port mapping, API launch port, Vite launch port, `DATABASE_URL`, `VITE_BACKEND_URL`, and `CORS_ORIGINS` together if you choose different ports.

### Start PostgreSQL

```powershell
docker compose up -d db
docker compose ps
```

Wait for the database health status to show `healthy`. Compose uses `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB` from `.env`; database files persist in the `postgres_data` volume.

### Install and start FastAPI

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py -m alembic upgrade head
py -m seed.seed_data
py -m uvicorn main:app --reload --port 8013
```

The API is at <http://127.0.0.1:8013>; interactive API documentation is at <http://127.0.0.1:8013/docs>. `GET /api/health` checks the API and runs a database query. Alembic creates and updates the schema. The seed command inserts missing sample products and leaves existing catalog values intact. Use `py -m seed.seed_data --refresh-metadata` only when intentionally refreshing mapped manufacturer image/source links; it never changes prices, stock, ratings, descriptions, or specifications.

Product detail responses include image alt text and an optional official manufacturer reference. Existing academic catalog entries are not automatically for sale; the owner must enable each actual product in the manager. New products default to enabled, and the owner can set real prices and stock. Product images must use HTTPS.

### Store manager and orders

Set `ADMIN_EMAIL`, `ADMIN_PASSWORD`, and `ADMIN_SESSION_SECRET` in the private `.env` before starting the backend. The manager is available at <http://127.0.0.1:5175/admin>. Use a long, unique password and keep the session secret private. Orders use cash on delivery, and stock is checked and deducted when an order is accepted. Cancelling an order restores stock; reopening a cancelled order checks stock again. The owner can record sales placed by phone or in person and update payment status, delivery fee, carrier, tracking number, and fulfillment status. Store data and buyer contact/address details are stored in PostgreSQL.

For the first login, the project `.env` contains a locally generated manager password. Read it locally; do not paste it into chat or commit `.env`.

### Existing database created before Alembic

For a database whose tables were created directly by SQLAlchemy, record its baseline once, then apply the additive provenance migration:

```powershell
cd backend
py -m alembic stamp 0001_initial_catalog
py -m alembic upgrade head
```

New installations run `py -m alembic upgrade head` without the stamp command.

### Install and start React

In a separate terminal from the repository root:

```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5175 --strictPort
```

Open <http://127.0.0.1:5175>.

## AI provider configuration

The shopping assistant only recommends products in the electronics catalog. Its default text response mode needs no provider credentials. Photo identification can use the configured SerpApi key through Google Lens, or Gemini/OpenAI vision keys. The browser reduces JPEG, PNG, or WebP uploads to 450 KB for SerpApi's 500 KB image-upload limit; those photos are sent to SerpApi for matching. For live seller prices, set `SERPAPI_API_KEY` in the private `.env`; the app searches localized Google results for Morocco (`gl=ma`, French) and displays MAD offers separately from catalog demo prices. It rejects offers that do not match the requested model and any requested color/storage variant. Search coverage is incomplete and seller prices can change; search terms are sent to SerpApi. For generated, catalog-grounded text, set one of `GEMINI_API_KEY` or `OPENAI_API_KEY` in the private `.env` file and set `AI_PROVIDER` to `gemini`, `openai`, or `auto`. Keys are used only by the backend and must never be added to frontend variables. Model names can be changed with `GEMINI_MODEL` and `OPENAI_MODEL`. `auto` prefers Gemini when configured and uses OpenAI when only its key is configured. If a configured provider is unavailable, text chat returns the deterministic local response; photo matching falls back to Google Lens when SerpApi is configured.

## API routes

- `GET /api/health` — API and database availability
- `GET /api/categories` — catalog categories and product counts
- `GET /api/products` — catalog list with optional query, category, brand, price, sort, and pagination parameters
- `GET /api/products/search` — search with the same filters (requires `q`)
- `GET /api/products/{product_id}` — product details
- `POST /api/ai/chat` — conversational shopping assistant with optional recent history
- `POST /api/ai/recommend` — ranked recommendations for a shopper query
- `POST /api/ai/compare` — compare two or three catalog products
- `GET /api/orders/shipping-fee` — configured cash-on-delivery shipping fee
- `POST /api/orders` — customer cash-on-delivery checkout for enabled products
- `/api/admin/*` — authenticated product, overview, order, sales, payment, and delivery management

## Checks

Run the backend tests from `backend` with PostgreSQL running:

```powershell
py -m unittest discover -s tests -v
```

Build the frontend from `frontend`:

```powershell
npm run build
```

Generated credentials, virtual environments, Node dependencies, and build outputs are excluded through `.gitignore`.
