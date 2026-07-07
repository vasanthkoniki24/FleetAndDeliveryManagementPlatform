# Fleet & Delivery Management Platform

A scalable backend platform that enables businesses to manage delivery operations, assign drivers, track deliveries in real time, and monitor fleet performance.

---

## Tech Stack

| Layer            | Technology                     |
|-------------------|---------------------------------|
| Language          | Python 3.11+                   |
| Framework         | FastAPI                        |
| Database          | PostgreSQL 15                  |
| ORM               | SQLAlchemy 2.x (async)         |
| Migrations        | Alembic                        |
| Auth              | JWT (access + refresh tokens)  |
| Caching           | Redis 7                        |
| Background Jobs   | Celery + Redis (broker)        |
| Real-Time         | WebSockets (FastAPI native)    |
| API Docs          | Swagger / OpenAPI (auto)       |
| Containerisation  | Docker + Docker Compose        |
| Testing           | Pytest + pytest-asyncio        |
| Email             | FastAPI-Mail (SMTP)            |
| Geo/Route         | geopy + Google Maps / OSRM     |

---

## Prerequisites

Make sure you have the following installed before you begin:

- Python 3.11 or higher
- Docker (v20+)
- Docker Compose (v2+)
- Git
- PostgreSQL 15 (only needed if running without Docker)
- Redis 7 (only needed if running without Docker)

---

## Project Structure

```
fleet-delivery-platform/
├── alembic/
├── app/
│   ├── main.py
│   ├── core/
│   ├── models/
│   ├── schemas/
│   ├── api/v1/
│   ├── services/
│   ├── tasks/
│   └── utils/
├── tests/
├── docker/
│   ├── Dockerfile
│   ├── Dockerfile.celery
│   └── nginx.conf
├── docker-compose.yml
├── docker-compose.dev.yml
├── alembic.ini
├── requirements.txt
├── .env.example
└── README.md
```

---

## 1. Clone the Repository

```bash
git clone https://github.com/your-org/fleet-delivery-platform.git
cd fleet-delivery-platform
```

---

## 2. Environment Configuration

Copy the example environment file and update the values as needed:

```bash
cp .env.example .env
```

Update `.env` with your own secrets:

```env
# App
APP_NAME=Fleet Delivery Platform
APP_ENV=development
DEBUG=true
SECRET_KEY=your-super-secret-key-here
API_V1_PREFIX=/api/v1
ALLOWED_ORIGINS=http://localhost:3000

# Database
DATABASE_URL=postgresql+asyncpg://postgres:password@db:5432/fleet_db
POSTGRES_USER=postgres
POSTGRES_PASSWORD=password
POSTGRES_DB=fleet_db

# Redis
REDIS_URL=redis://redis:6379/0

# JWT
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# Celery
CELERY_BROKER_URL=redis://redis:6379/1
CELERY_RESULT_BACKEND=redis://redis:6379/2

# Email (SMTP)
MAIL_USERNAME=your@email.com
MAIL_PASSWORD=yourpassword
MAIL_FROM=noreply@fleetplatform.com
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587

# Geo
GEO_FENCE_RADIUS_METERS=100
OSRM_BASE_URL=http://router.project-osrm.org
```

> **Note:** When running via Docker Compose, use the service names (`db`, `redis`) as hostnames instead of `localhost`.

---

## 3. Running with Docker (Recommended)

The project ships with a full Docker Compose stack: **FastAPI app + Celery worker + Celery beat + PostgreSQL + Redis**.

### 3.1 Build and start all services

```bash
docker compose up --build
```

Run in detached mode:

```bash
docker compose up --build -d
```

### 3.2 Services started

| Service       | Description                | Port  |
|---------------|------------------------------|-------|
| app           | FastAPI application         | 8000  |
| celery_worker | Background task worker      | -     |
| celery_beat   | Periodic task scheduler     | -     |
| db            | PostgreSQL 15                | 5432  |
| redis         | Redis 7 (cache + broker)     | 6379  |

### 3.3 Run database migrations inside the container

```bash
docker compose exec app alembic upgrade head
```

### 3.4 Create a superuser (optional, if implemented)

```bash
docker compose exec app python -m app.scripts.create_superuser
```

### 3.5 View logs

```bash
docker compose logs -f app
docker compose logs -f celery_worker
```

### 3.6 Stop the stack

```bash
docker compose down
```

Stop and remove volumes (fresh DB on next start):

```bash
docker compose down -v
```

---

## 4. Development Mode (Docker with hot-reload)

Use the dev compose override for local development with live code reload:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```

---

## 5. Running Without Docker (Manual Setup)

### 5.1 Create and activate a virtual environment

```bash
python3.11 -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate
```

### 5.2 Install dependencies

```bash
pip install -r requirements.txt
```

### 5.3 Start PostgreSQL and Redis locally

Make sure PostgreSQL 15 and Redis 7 are running locally, and that `DATABASE_URL` / `REDIS_URL` in `.env` point to `localhost`.

### 5.4 Run database migrations

```bash
alembic upgrade head
```

### 5.5 Start the FastAPI application

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 5.6 Start Celery worker (in a separate terminal)

```bash
celery -A app.tasks.celery_app worker --loglevel=info -Q notifications,geo,analytics
```

### 5.7 Start Celery beat (in a separate terminal)

```bash
celery -A app.tasks.celery_app beat --loglevel=info
```

---

## 6. Database Migrations (Alembic)

Generate a new migration after model changes:

```bash
alembic revision --autogenerate -m "description of change"
```

Apply migrations:

```bash
alembic upgrade head
```

Rollback last migration:

```bash
alembic downgrade -1
```

---

## 7. Running Tests

```bash
pytest -v
```

Run with coverage:

```bash
pytest --cov=app --cov-report=term-missing
```

Run a specific test file:

```bash
pytest tests/test_deliveries.py -v
```

---

## 8. API Documentation

Once the app is running, interactive API docs are available at:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI schema: `http://localhost:8000/openapi.json`

---

## 9. WebSocket Endpoint

Real-time driver location streaming:

```
ws://localhost:8000/ws/tracking/{delivery_id}
```

---

## 10. Key API Routes

| Module      | Base Path            |
|-------------|------------------------|
| Auth        | `/api/v1/auth`        |
| Drivers     | `/api/v1/drivers`     |
| Vehicles    | `/api/v1/vehicles`    |
| Deliveries  | `/api/v1/deliveries`  |
| Tracking    | `/api/v1/tracking`    |
| Analytics   | `/api/v1/analytics`   |

Full endpoint map is available in the project context / Swagger docs.

---

## 11. Roles & Permissions

| Feature                | Admin | Dispatcher | Driver |
|--------------------------|:-----:|:----------:|:------:|
| Register users          | ✓     |            |        |
| Manage drivers          | ✓     |            |        |
| Manage vehicles         | ✓     |            |        |
| View all deliveries     | ✓     | ✓          |        |
| Create delivery orders  |       | ✓          |        |
| Assign drivers/vehicles | ✓     | ✓          |        |
| Update delivery status  |       | ✓          | ✓      |
| View assigned deliveries|       |            | ✓      |
| Update own location     |       |            | ✓      |
| View analytics          | ✓     |            |        |
| Suspend drivers         | ✓     |            |        |

---

## 12. Troubleshooting

**Port already in use**
```bash
docker compose down
sudo lsof -i :8000
```

**Database connection errors**
- Confirm `DATABASE_URL` matches the service name (`db`) when using Docker, or `localhost` when running manually.
- Confirm the `db` container is healthy: `docker compose ps`

**Celery tasks not running**
- Confirm `celery_worker` and `celery_beat` containers are up: `docker compose ps`
- Check broker connectivity: `CELERY_BROKER_URL` should point to the `redis` service.

**Reset everything (fresh start)**
```bash
docker compose down -v
docker compose up --build
docker compose exec app alembic upgrade head
```

