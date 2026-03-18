# AltuLife Health and Digital Metrics Dashboard

## Overview
AltuLife is a local-first analytics application that ingests HealthKit and Screen Time exports, stores raw records in PostgreSQL, computes daily health and digital behavior metrics, calculates a daily Valence Score, and presents the results in a React dashboard.

The project is organized as a simple end-to-end pipeline:

1. Ingest raw JSON exports into PostgreSQL raw tables.
2. Normalize Screen Time usage into unified app usage events.
3. Compute daily body metrics and daily digital metrics.
4. Compute a daily Valence Score using rolling personal baselines.
5. Expose read-only REST endpoints through FastAPI.
6. Render the data in a React dashboard.

## Tech Stack
- Backend: Python, FastAPI, SQLAlchemy, PostgreSQL
- Frontend: React, Material UI, Recharts, Axios, Vite
- Data handling: Python `datetime`, `zoneinfo`

## Repository Structure
```text
backend/
  app/
    api/
    database/
    ingestion/
    metrics/
    models/
    scoring/
    services/
  requirements.txt
frontend/
  src/
    api/
    components/
    pages/
scripts/
data/
README.md
```

## Prerequisites
- Python with `pip`
- Node.js with `npm`
- PostgreSQL running locally

## Environment Configuration
Copy the example environment file and update the database connection if needed:

```bash
cp .env.example .env
```

Example configuration:

```env
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=altu
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/altu
```

## Installation

### Backend
Install backend dependencies from the `backend` directory:

```bash
cd backend
python -m pip install -r requirements.txt
cd ..
```

### Frontend
Install frontend dependencies from the `frontend` directory:

```bash
cd frontend
npm install
cd ..
```

## Data Files
Place the source files in the `data/` directory:

- `data/healthkit_export.json`
- `data/screentime_log.json`

## Database Setup
Use the built-in connectivity check and table creation scripts:

```bash
python -m backend.app.database.test_connection
python -m backend.app.database.create_tables
```

## Data Processing Workflow
Run the pipeline scripts from the repository root in the following order:

```bash
python scripts/ingest_data.py --profile --reset
python scripts/normalize_usage.py --reset
python scripts/compute_body_metrics.py --reset
python scripts/compute_digital_metrics.py --reset --timezone America/Los_Angeles
python scripts/compute_valence_scores.py --reset
```

Notes:
- `--reset` clears the target table before recomputing, which is useful during local development.
- `--profile` prints a quick summary of the raw HealthKit and Screen Time inputs before insertion.
- `--timezone` is recommended for digital metric computation so local-day grouping matches the source data.

## Running the Backend
Start the FastAPI server with:

```bash
uvicorn backend.app.main:app --reload
```

The backend runs locally at:

- `http://localhost:8000`

## Running the Frontend
Start the React dashboard with:

```bash
cd frontend
npm start
```

The frontend runs locally at:

- `http://localhost:3000`

The dashboard expects the backend API to be available at `http://localhost:8000`.

## API Endpoints
The backend currently exposes the following read-only endpoints:

- `GET /health`
- `GET /valence/trend`
- `GET /metrics/body`
- `GET /metrics/digital`
- `GET /metrics/social-breakdown`
- `GET /dashboard/summary`

## Output Tables
The pipeline writes to the following main tables:

- `raw_healthkit_events`
- `raw_screentime_sessions`
- `raw_screentime_url_visits`
- `normalized_app_usage_events`
- `daily_body_metrics`
- `daily_digital_metrics`
- `daily_social_media_breakdown`
- `daily_valence_scores`
