# Render Deployment

## Deployment Shape

The project is configured for Render with:

- one Python web service
- one managed Render Postgres database
- Alembic migrations before deploy
- Uvicorn bound to `0.0.0.0` and `$PORT`
- generated admin key for simulation mutation endpoints

Render-specific files:

- [render.yaml](C:/Users/netan/OneDrive/Documents/Agents-Maggical-v1/render.yaml)
- [.python-version](C:/Users/netan/OneDrive/Documents/Agents-Maggical-v1/.python-version)

## Blueprint

The Blueprint creates:

- `agents-maggical-api`
- `agents-maggical-postgres`

The service receives `DATABASE_URL` from the managed database resource. The app normalizes Render's Postgres URL into SQLAlchemy's `postgresql+psycopg://` driver format.

## Commands

Build command:

```bash
python -m pip install --upgrade pip && python -m pip install -e .
```

Pre-deploy command:

```bash
alembic upgrade head
```

Start command:

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

## First Production Seed

After the first deploy succeeds, seed the city model and initial simulation data with:

```bash
curl -X POST https://YOUR_RENDER_SERVICE.onrender.com/simulation/seed \
  -H "x-admin-api-key: YOUR_ADMIN_API_KEY"
```

Then run a daily simulation tick:

```bash
curl -X POST https://YOUR_RENDER_SERVICE.onrender.com/simulation/tick \
  -H "Content-Type: application/json" \
  -H "x-admin-api-key: YOUR_ADMIN_API_KEY" \
  -d "{}"
```

## Public Read Endpoints

These are intended for the frontend:

```bash
GET /health
GET /health/db
GET /cities
GET /cities/{city_id}
GET /cities/{city_id}/summary
GET /cities/{city_id}/opportunities
GET /cities/{city_id}/decisions
GET /cities/{city_id}/leaderboard
POST /users/waitlist
```

## Protected Mutation Endpoints

When `ADMIN_API_KEY` is configured, these require `x-admin-api-key`:

```bash
POST /simulation/seed
POST /simulation/tick
```

## Render Notes

Render's official FastAPI guide uses Uvicorn with `--host 0.0.0.0 --port $PORT`. Render Postgres exposes a connection string through the dashboard and Blueprint references. Render also supports `.python-version` for selecting the Python runtime and `generateValue: true` for secrets in Blueprint environment variables.
