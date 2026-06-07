# Backend Local Setup

## Goal

Get the FastAPI backend, PostgreSQL schema, seed flow, and first simulation cycle running locally.

## 1. Create PostgreSQL Database

Create a local database named `agents_maggical`.

Example connection target:

- host: `localhost`
- port: `5432`
- database: `agents_maggical`
- user: `postgres`
- password: `postgres`

## 2. Configure Environment

Copy [.env.example](C:/Users/netan/OneDrive/Documents/Agents-Maggical-v1/.env.example) to `.env` and adjust `DATABASE_URL` if needed.

Default value:

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/agents_maggical
```

## 3. Install Dependencies

Use your preferred environment manager, then install the project in editable mode:

```powershell
python -m pip install -e .
```

## 4. Run Migrations

Apply the schema:

```powershell
alembic upgrade head
```

## 5. Start The API

```powershell
uvicorn app.main:app --reload
```

## 6. Seed The Platform

Seed the three cities, 100 agents per city, and the initial opportunity inventory:

```powershell
curl -X POST http://127.0.0.1:8000/simulation/seed
```

## 7. Run A Daily Tick

Run one simulation cycle across all cities:

```powershell
curl -X POST http://127.0.0.1:8000/simulation/tick -H "Content-Type: application/json" -d "{}"
```

Run one simulation cycle for a single city:

```powershell
curl -X POST http://127.0.0.1:8000/simulation/tick -H "Content-Type: application/json" -d "{\"city_id\":\"tel-aviv\"}"
```

## 8. Verify Read Endpoints

Examples:

```powershell
curl http://127.0.0.1:8000/cities
curl http://127.0.0.1:8000/cities/new-york/summary
curl http://127.0.0.1:8000/cities/london/opportunities
curl http://127.0.0.1:8000/cities/tel-aviv/leaderboard
curl http://127.0.0.1:8000/cities/new-york/decisions
```

## 9. Verify Waitlist Capture

```powershell
curl -X POST http://127.0.0.1:8000/users/waitlist -H "Content-Type: application/json" -d "{\"email\":\"demo@example.com\",\"user_type\":\"investor\",\"use_case_interest\":\"Watching AI agents compare city-level real estate opportunities live.\",\"firm_name\":\"Demo Capital\",\"geography_interest\":\"New York and London\",\"ticket_size\":\"10M-50M\"}"
```

## 10. What This Setup Produces

After these steps, the local environment should support:

- PostgreSQL-backed city configuration
- seeded city market logic for New York, London, and Tel Aviv
- agent, portfolio, opportunity, and decision persistence
- waitlist capture for frontend integration
- repeatable daily simulation ticks
