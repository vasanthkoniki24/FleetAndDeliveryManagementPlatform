# Fleet & Delivery Management Platform — Project Context

## Assignment Summary
A scalable backend platform that enables businesses to manage delivery operations,
assign drivers, track deliveries in real time, and monitor fleet performance.

---

## Tech Stack

| Layer               | Technology                          |
|---------------------|-------------------------------------|
| Language            | Python 3.11+                        |
| Framework           | FastAPI                             |
| Database            | PostgreSQL 15                       |
| ORM                 | SQLAlchemy 2.x (async)             |
| Migrations          | Alembic                             |
| Auth                | JWT (access + refresh tokens)       |
| Caching             | Redis 7                             |
| Background Jobs     | Celery + Redis (broker)             |
| Real-Time           | WebSockets (FastAPI native)         |
| API Docs            | Swagger / OpenAPI (auto)            |
| Containerisation    | Docker + Docker Compose             |
| Testing             | Pytest + pytest-asyncio             |
| Email               | FastAPI-Mail (SMTP)                 |
| Geo/Route           | geopy + Google Maps / OSRM          |

---

## Project Directory Structure

```
fleet-delivery-platform/
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app factory
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py              # Pydantic Settings
│   │   ├── database.py            # Async SQLAlchemy engine + session
│   │   ├── redis_client.py        # Redis connection pool
│   │   ├── security.py            # JWT encode/decode, password hashing
│   │   ├── dependencies.py        # Reusable FastAPI Depends
│   │   └── exceptions.py          # Custom exception classes + handlers
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py                # Declarative base + mixins (timestamps)
│   │   ├── user.py                # User model (roles: admin/dispatcher/driver)
│   │   ├── driver.py              # Driver model
│   │   ├── vehicle.py             # Vehicle model
│   │   ├── delivery.py            # Delivery order model
│   │   ├── route_assignment.py    # Route assignment model
│   │   ├── tracking.py            # Location tracking model
│   │   └── notification.py        # Notification model
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── driver.py
│   │   ├── vehicle.py
│   │   ├── delivery.py
│   │   ├── route_assignment.py
│   │   ├── tracking.py
│   │   ├── notification.py
│   │   └── analytics.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── router.py          # Aggregates all v1 routers
│   │   │   ├── auth.py
│   │   │   ├── drivers.py
│   │   │   ├── vehicles.py
│   │   │   ├── deliveries.py
│   │   │   ├── tracking.py
│   │   │   ├── analytics.py
│   │   │   └── websockets.py      # WebSocket endpoint
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py
│   │   ├── driver_service.py
│   │   ├── vehicle_service.py
│   │   ├── delivery_service.py
│   │   ├── route_service.py       # Route assignment + geo-fencing + optimization
│   │   ├── tracking_service.py
│   │   ├── notification_service.py
│   │   ├── analytics_service.py
│   │   └── cache_service.py       # Redis read/write abstractions
│   ├── tasks/
│   │   ├── __init__.py
│   │   ├── celery_app.py          # Celery instance
│   │   ├── notification_tasks.py  # Email + push notification tasks
│   │   ├── analytics_tasks.py     # Periodic analytics recompute
│   │   └── geo_tasks.py           # Geo-fencing detection tasks
│   └── utils/
│       ├── __init__.py
│       ├── pagination.py
│       ├── filters.py
│       └── geo.py                 # Haversine distance, geo-fence check
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_drivers.py
│   ├── test_vehicles.py
│   ├── test_deliveries.py
│   ├── test_tracking.py
│   └── test_analytics.py
├── docker/
│   ├── Dockerfile
│   ├── Dockerfile.celery
│   └── nginx.conf
├── docker-compose.yml
├── docker-compose.dev.yml
├── alembic.ini
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── project_context.md
```

---

## Database Schema

### users
| Column          | Type          | Notes                          |
|-----------------|---------------|--------------------------------|
| id              | UUID PK       |                                |
| email           | VARCHAR UNIQUE|                                |
| hashed_password | VARCHAR       |                                |
| full_name       | VARCHAR       |                                |
| role            | ENUM          | admin / dispatcher / driver    |
| is_active       | BOOLEAN       | default true                   |
| created_at      | TIMESTAMP     |                                |
| updated_at      | TIMESTAMP     |                                |

### drivers
| Column            | Type       | Notes                        |
|-------------------|------------|------------------------------|
| id                | UUID PK    |                              |
| user_id           | UUID FK    | → users.id                   |
| driver_name       | VARCHAR    |                              |
| license_number    | VARCHAR    | UNIQUE                       |
| phone_number      | VARCHAR    |                              |
| vehicle_id        | UUID FK    | → vehicles.id (nullable)     |
| availability_status| ENUM      | available/on_delivery/suspended|
| created_at        | TIMESTAMP  |                              |
| updated_at        | TIMESTAMP  |                              |

### vehicles
| Column         | Type       | Notes                         |
|----------------|------------|-------------------------------|
| id             | UUID PK    |                               |
| vehicle_number | VARCHAR    | UNIQUE                        |
| vehicle_type   | VARCHAR    | van / truck / bike / car      |
| capacity       | FLOAT      | kg                            |
| fuel_type      | ENUM       | petrol / diesel / electric    |
| status         | ENUM       | available / in_use / maintenance|
| created_at     | TIMESTAMP  |                               |
| updated_at     | TIMESTAMP  |                               |

### deliveries
| Column           | Type       | Notes                              |
|------------------|------------|------------------------------------|
| id               | UUID PK    |                                    |
| order_number     | VARCHAR    | UNIQUE, auto-generated             |
| customer_name    | VARCHAR    |                                    |
| pickup_address   | TEXT       |                                    |
| delivery_address | TEXT       |                                    |
| pickup_lat       | FLOAT      |                                    |
| pickup_lng       | FLOAT      |                                    |
| delivery_lat     | FLOAT      |                                    |
| delivery_lng     | FLOAT      |                                    |
| package_weight   | FLOAT      | kg                                 |
| delivery_priority| ENUM       | low / medium / high / urgent       |
| scheduled_time   | TIMESTAMP  |                                    |
| delivery_status  | ENUM       | pending/assigned/picked_up/in_transit/delivered/cancelled |
| created_by       | UUID FK    | → users.id                         |
| pending_at       | TIMESTAMP  |                                    |
| assigned_at      | TIMESTAMP  |                                    |
| picked_up_at     | TIMESTAMP  |                                    |
| in_transit_at    | TIMESTAMP  |                                    |
| delivered_at     | TIMESTAMP  |                                    |
| cancelled_at     | TIMESTAMP  |                                    |
| created_at       | TIMESTAMP  |                                    |
| updated_at       | TIMESTAMP  |                                    |

### route_assignments
| Column                | Type       | Notes                   |
|-----------------------|------------|-------------------------|
| id                    | UUID PK    |                         |
| delivery_id           | UUID FK    | → deliveries.id         |
| driver_id             | UUID FK    | → drivers.id            |
| vehicle_id            | UUID FK    | → vehicles.id           |
| assigned_by           | UUID FK    | → users.id              |
| assignment_time       | TIMESTAMP  |                         |
| estimated_distance_km | FLOAT      |                         |
| estimated_delivery_time| TIMESTAMP |                         |
| optimized_route       | JSONB      | route waypoints         |
| created_at            | TIMESTAMP  |                         |

### tracking_locations
| Column          | Type       | Notes                           |
|-----------------|------------|---------------------------------|
| id              | UUID PK    |                                 |
| delivery_id     | UUID FK    | → deliveries.id                 |
| driver_id       | UUID FK    | → drivers.id                    |
| latitude        | FLOAT      |                                 |
| longitude       | FLOAT      |                                 |
| speed           | FLOAT      | km/h                            |
| delivery_status | VARCHAR    |                                 |
| recorded_at     | TIMESTAMP  |                                 |

### notifications
| Column        | Type       | Notes                            |
|---------------|------------|----------------------------------|
| id            | UUID PK    |                                  |
| user_id       | UUID FK    | → users.id                       |
| delivery_id   | UUID FK    | → deliveries.id (nullable)       |
| type          | ENUM       | assigned/started/delayed/completed/cancelled |
| message       | TEXT       |                                  |
| is_read       | BOOLEAN    | default false                    |
| created_at    | TIMESTAMP  |                                  |

---

## API Endpoints (Full Map)

### Auth  — `/api/v1/auth`
| Method | Path              | Role      | Description              |
|--------|-------------------|-----------|--------------------------|
| POST   | /register         | Public    | Register new user        |
| POST   | /login            | Public    | Login, get tokens        |
| POST   | /refresh          | Auth      | Refresh access token     |
| POST   | /logout           | Auth      | Invalidate refresh token |

### Drivers  — `/api/v1/drivers`
| Method | Path              | Role           | Description          |
|--------|-------------------|----------------|----------------------|
| POST   | /                 | Admin          | Create driver        |
| GET    | /                 | Admin/Dispatch | List drivers         |
| GET    | /{id}             | Admin/Dispatch | Get driver detail    |
| PUT    | /{id}             | Admin          | Update driver        |
| DELETE | /{id}             | Admin          | Remove driver        |
| PATCH  | /{id}/suspend     | Admin          | Suspend driver       |
| PATCH  | /{id}/availability| Admin/Driver   | Update availability  |

### Vehicles  — `/api/v1/vehicles`
| Method | Path   | Role  | Description       |
|--------|--------|-------|-------------------|
| POST   | /      | Admin | Add vehicle       |
| GET    | /      | Admin | List vehicles     |
| GET    | /{id}  | Admin | Get vehicle       |
| PUT    | /{id}  | Admin | Update vehicle    |
| DELETE | /{id}  | Admin | Remove vehicle    |

### Deliveries  — `/api/v1/deliveries`
| Method | Path              | Role                | Description               |
|--------|-------------------|---------------------|---------------------------|
| POST   | /                 | Dispatcher          | Create delivery order     |
| GET    | /                 | Admin/Dispatch      | List with search+filter   |
| GET    | /{id}             | Admin/Dispatch/Driver| Get delivery detail      |
| PUT    | /{id}             | Dispatcher          | Update delivery           |
| DELETE | /{id}             | Dispatcher/Admin    | Cancel delivery           |
| POST   | /{id}/assign      | Dispatcher          | Assign driver + vehicle   |
| POST   | /{id}/reassign    | Dispatcher          | Reassign delivery         |
| PATCH  | /{id}/status      | Driver/Dispatcher   | Update delivery status    |

### Tracking  — `/api/v1/tracking`
| Method | Path                    | Role       | Description            |
|--------|-------------------------|------------|------------------------|
| POST   | /location               | Driver     | Push location update   |
| GET    | /{delivery_id}          | Any Auth   | Get location history   |
| GET    | /{delivery_id}/latest   | Any Auth   | Latest location only   |

### WebSocket
| Path                            | Description                        |
|---------------------------------|------------------------------------|
| /ws/tracking/{delivery_id}      | Real-time driver location stream   |

### Analytics  — `/api/v1/analytics`
| Method | Path        | Role  | Description              |
|--------|-------------|-------|--------------------------|
| GET    | /dashboard  | Admin | Full KPI dashboard       |
| GET    | /drivers    | Admin | Per-driver performance   |
| GET    | /deliveries | Admin | Delivery trend report    |

---

## Role Permission Matrix

| Feature                  | Admin | Dispatcher | Driver |
|--------------------------|-------|------------|--------|
| Register users           | ✓     |            |        |
| Manage drivers           | ✓     |            |        |
| Manage vehicles          | ✓     |            |        |
| View all deliveries      | ✓     | ✓          |        |
| Create delivery orders   |       | ✓          |        |
| Assign drivers/vehicles  | ✓     | ✓          |        |
| Update delivery status   |       | ✓          | ✓      |
| View assigned deliveries |       |            | ✓      |
| Update own location      |       |            | ✓      |
| View analytics           | ✓     |            |        |
| Suspend drivers          | ✓     |            |        |

---

## Delivery Status State Machine

```
PENDING → ASSIGNED → PICKED_UP → IN_TRANSIT → DELIVERED
   ↓           ↓          ↓            ↓
CANCELLED  CANCELLED  CANCELLED   CANCELLED
```
Each transition records a timestamp on the delivery row.

---

## Redis Usage Strategy

| Key Pattern                          | TTL      | Purpose                        |
|--------------------------------------|----------|--------------------------------|
| `driver:location:{driver_id}`        | 60s      | Live driver lat/lng/speed      |
| `delivery:status:{delivery_id}`      | 300s     | Cached delivery status         |
| `analytics:dashboard`                | 300s     | Cached dashboard KPIs          |
| `analytics:drivers`                  | 300s     | Cached driver stats            |
| `blacklist:token:{jti}`              | token TTL| Revoked JWT refresh tokens     |
| `ws:connections:{delivery_id}`       | session  | Active WebSocket connections   |

---

## Celery Tasks

| Task                              | Trigger                        | Queue       |
|-----------------------------------|--------------------------------|-------------|
| send_email_notification           | Delivery event                 | notifications|
| send_push_notification            | Delivery event                 | notifications|
| check_geo_fence                   | Every location push            | geo         |
| recompute_analytics_cache         | Every 5 minutes (beat)         | analytics   |
| detect_delayed_deliveries         | Every 10 minutes (beat)        | analytics   |

---

## WebSocket Flow

```
Driver App                     Server                     Dispatcher App
    |                             |                              |
    |-- WS Connect /ws/tracking/{id} -->|                        |
    |                             |<-- WS Connect /ws/tracking/{id} --|
    |                             |                              |
    |-- { lat, lng, speed, status } -->|                        |
    |                             |-- Broadcast to room -------->|
    |                             |-- Save to DB (tracking_locations)|
    |                             |-- Update Redis cache         |
    |                             |-- Trigger geo-fence task     |
```

---

## Bonus Features

### Route Optimization
- On route assignment, call OSRM (open-source) or Google Maps Directions API
- Store optimized waypoints as JSONB in `route_assignments.optimized_route`
- Endpoint returns estimated time + distance

### Geo-Fencing
- On each location update, Celery task checks distance to pickup/delivery coords
- Uses Haversine formula with configurable radius (default 100m)
- Auto-triggers `PICKED_UP` or `DELIVERED` status if within radius

### Docker Support
- `Dockerfile` — FastAPI app
- `Dockerfile.celery` — Celery worker
- `docker-compose.yml` — Full stack: app + celery + celery-beat + postgres + redis

---

## Environment Variables (.env.example)

```env
# App
APP_NAME=Fleet Delivery Platform
APP_ENV=development
DEBUG=true
SECRET_KEY=your-super-secret-key-here
API_V1_PREFIX=/api/v1
ALLOWED_ORIGINS=http://localhost:3000

# Database
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/fleet_db

# Redis
REDIS_URL=redis://localhost:6379/0

# JWT
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# Celery
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2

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

---

## Git Branch Strategy

```
main                    → Production-ready, protected
develop                 → Integration branch, all accounts merge here
  └── feature/account1-foundation
  └── feature/account2-deliveries
  └── feature/account3-websockets
  └── feature/account4-celery-analytics
  └── feature/account5-docker-tests
```

**Merge order:** account1 → account2 → account3 → account4 → account5 → develop → main

---

## Implementation Batches (Multi-Account)

### Account 1 — Foundation, Auth, Drivers, Vehicles
Branch: `feature/account1-foundation`

### Account 2 — Deliveries, Route Assignment
Branch: `feature/account2-deliveries`

### Account 3 — WebSockets, Real-Time Tracking, Geo-Fencing
Branch: `feature/account3-websockets`

### Account 4 — Celery Tasks, Notifications, Analytics, Redis Caching
Branch: `feature/account4-celery-analytics`

### Account 5 — Docker, Tests, README, Postman Collection
Branch: `feature/account5-docker-tests`