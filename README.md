# GlobeIntel

GlobeIntel pairs an explicitly labelled demo dataset with a backend pipeline for sourced economic observations. Demo values and provider observations are separate modes; a failed provider request never falls back to demo values.

## Economic data coverage

| Indicator | Source | Access | Notes |
| --- | --- | --- | --- |
| India CPI inflation | MoSPI eSankhyiki MCP | No key observed for the official metadata/data calls | Monthly All India / Combined / General CPI; missing inflation values are skipped. |
| India CPI, GDP growth | World Bank Indicators API | No key | Annual historical data. |
| Global CPI, GDP growth | World Bank Indicators API | No key | World aggregate, annual historical data. |
| US Federal Funds, USD/INR, Brent crude | FRED API | Requires `FRED_API_KEY` | Brent is attributed to EIA through FRED; USD/INR is the FRED noon buying rate, not RBI's reference rate. |
| RBI repo, Sensex, metro fuel prices | Official RBI, BSE, PPAC pages | Automated machine-readable access not confirmed | Kept unavailable; the pipeline does not scrape or invent values for these series. |

Stored observations include provider, source URL, period, retrieval timestamp and (when supplied by the provider) publication metadata. `LIVE` means the latest stored period passes the configured freshness threshold, not that it is real-time. `HISTORICAL`, `STALE`, `UNAVAILABLE`, and `NOT_CONFIGURED` are reported per series. The dashboard preserves the last stored observation after a provider failure and shows its stale status.

## Run locally (Windows PowerShell)

1. Install backend requirements and configure the environment:

   ```powershell
   cd backend
   python -m pip install -r requirements.txt
   Copy-Item .env.example .env
   ```

   Set `FRED_API_KEY` in the environment or `.env` to enable FRED series. The default local database is SQLite. For PostgreSQL, set `DATABASE_URL` to a `postgresql+psycopg://...` connection URL.

2. Apply the schema and start the API:

   ```powershell
   python -m alembic upgrade head
   python -m uvicorn app.main:app --reload
   ```

   FastAPI also creates missing tables and seeds the series catalog on startup. The scheduler performs an initial refresh and then runs daily at 02:00 UTC; set `DATA_SCHEDULER_ENABLED=false` to disable it.

3. In a second terminal, start the frontend:

   ```powershell
   cd frontend
   npm.cmd install
   Copy-Item .env.example .env
   npm.cmd run dev
   ```

   Vite proxies `/api` and `/health` to `http://127.0.0.1:8000` during development. For a deployed frontend, set `VITE_API_BASE_URL` to the backend origin at build time and set the backend's `ECONOMIC_CORS_ORIGINS` to the frontend origin.

## API

- `GET /health` — API and database health.
- `GET /api/v1/economic/dashboard` — all catalog series, latest values, histories, source attribution and status counts.
- `GET /api/v1/economic/sources` — catalog, provider access notes and latest periods.
- `GET /api/v1/economic/observations/{series_id}?start=YYYY-MM&end=YYYY-MM&limit=500` — stored history (limit 1–5000).
- `POST /api/v1/economic/refresh` — manual ingestion; requires `INGESTION_API_TOKEN` as a Bearer token. Configure the token before enabling this route.
- `POST /api/v1/auth/register` and `POST /api/v1/auth/login` — create an account or receive a signed JWT. Passwords are PBKDF2-SHA256 hashed.
- `GET /api/v1/auth/me` and `PUT /api/v1/profile` — read/update the authenticated user's profile.
- `GET|POST /api/v1/expenses`, `DELETE /api/v1/expenses/{id}` — private, owner-scoped expense operations.
- `POST /api/v1/expenses/import` — import CSV text (`date,merchant,category,amount`; a blank category is suggested by the expense classifier).
- `GET|PUT /api/v1/budgets` and `GET /api/v1/alerts` — per-user monthly category limits and in-app threshold alerts.
- `POST /api/v1/expenses/categorize` — TF-IDF/logistic-regression category suggestion.
- `GET /api/v1/expenses/anomalies` and `GET /api/v1/ml/metrics` — per-user anomaly results and model evaluation details.
- `POST /api/v1/assistant/ask` — authenticated, rate-limited answers grounded only in stored observations, with source URLs and periods.

Interactive API documentation is available at `/docs`. The dashboard reads only the stored dashboard endpoint; it does not call providers from the browser. The independent **Demo Data** button continues to load the bundled illustrative sample.

## Accounts and personal finance

The onboarding flow registers an account through the API, saves a profile, and creates the user's category budgets. The backend scopes expense, budget, alert, profile, and assistant routes to the signed-in user. For a seeded demo account, set `DEMO_EMAIL` and `DEMO_PASSWORD` (at least 10 characters) in `backend/.env`, then run `python -m app.seed_demo` from `backend/`. The command never prints the password. In production, set a unique `JWT_SECRET` of at least 32 characters and `APP_ENV=production`.

The assistant is currently a source-grounded retrieval response, not a Gemini-generated conversation. If a relevant observation is missing, it says so; observed values alone are not presented as causal explanations or forecasts. ML evaluation currently uses curated synthetic examples, so displayed scores are not production-performance claims. Isolation Forest is unsupervised and does not report precision/recall without labelled anomalies. When native scikit-learn libraries are unavailable, the service uses a portable implementation of the same model families.

## Schema and tests

Alembic migrations live in `backend/alembic/`. Run the focused backend suite from `backend/`:

```powershell
python -m pytest -q
```

Build the frontend from `frontend/`:

```powershell
npm.cmd run build
```
