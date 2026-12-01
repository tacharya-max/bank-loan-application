# Bank Loan Application Management System

A backend application built using **Python and FastAPI** to manage loan applications, user authentication, loan assignments, and loan status updates.

## 1. Project Overview

The Bank Loan Application Management System provides APIs for managing the complete loan application lifecycle.

Main features:

- User Signup and Login
- JWT Authentication and Authorization
- Access Token and Refresh Token Management
- Loan Application CRUD Operations
- Role-Based Access Control (RBAC)
- Loan Officer Assignment
- Loan Status Management
- Redis Caching and Rate Limiting
- Celery Background Tasks
- Structured Logging and Request Tracking
- Health Checks and Prometheus Metrics
- Automated Testing using Pytest
- Docker-based Deployment

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | REST API development |
| PostgreSQL | Relational database |
| SQLAlchemy | ORM |
| Alembic | Database migrations |
| JWT | Authentication |
| Redis | Caching, token blacklist and rate limiting |
| Celery | Background task processing |
| Pytest | Automated testing |
| Docker | Containerization |
| Gunicorn | Production application server |
| Prometheus | Application metrics |

## 3. Project Structure

```text
bank-loan-application/
│
├── alembic/              # Database migrations
├── models/               # SQLAlchemy database models
├── routers/              # API routes
├── schemas/              # Request and response schemas
├── utils/                # Helper functions and utilities
├── tests/                # Automated tests
│
├── main.py               # FastAPI application entry point
├── database.py           # Database configuration
├── config.py             # Application configuration
├── celery_app.py         # Celery configuration
├── tasks.py              # Background tasks
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

## 4. Database Entities

### User

Stores user information and authentication details.

- id
- full_name
- email
- phone
- hashed_password
- role
- is_active
- created_at

### LoanApplication

Stores loan application information.

- application_id
- user_id
- assigned_officer_id
- loan_type
- loan_amount
- loan_status
- city
- state
- pincode
- created_at

**Relationships:**
- A user can create multiple loan applications.
- A loan application belongs to one applicant.
- A loan application can be assigned to a loan officer.
- A loan officer can manage multiple assigned applications.

## 5. Role-Based Permission Model

The application supports three roles:

| Operation | Applicant | Officer | Admin |
|---|---|---|---|
| Create loan | Yes | No | Yes |
| View own loans | Yes | Yes, assigned loans | Yes, all loans |
| Update own loan | Yes | No | Yes |
| Delete own loan | Yes | No | Yes |
| Assign loan officer | No | No | Yes |
| Update loan status | No | Yes, assigned loans | Yes |

Access is validated using authentication, role-based permissions and ownership checks to prevent unauthorized access.

## 6. Authentication

The application uses JWT-based authentication.

Supported operations:

- Signup
- Login
- Access Token generation
- Refresh Token generation
- Token refresh
- Logout
- Token revocation using Redis blacklist

## 7. API Endpoints

All core application APIs are available under `/api/v1`.

| Module | Endpoint |
|---|---|
| Authentication | `/api/v1/auth/` |
| Loan Applications | `/api/v1/loan-applications/` |
| Loan Status | `/api/v1/loan-status/` |

Additional monitoring endpoints:

- `/health` – Application health check
- `/ready` – Database and Redis readiness check
- `/metrics` – Prometheus metrics

Interactive API documentation:

`http://localhost:8000/docs`

## 8. Environment Configuration

Create your environment file using the example:

```bash
cp .env.example .env
```

Configure the required database credentials, database URL, JWT secret key and Redis settings in `.env`.

**Important:** Never commit the actual `.env` file or expose secret keys and database passwords.

## 9. Run Using Docker

Make sure Docker and Docker Compose are installed.

Build and start all services:

```bash
sudo docker compose up --build -d
```

Check running containers:

```bash
sudo docker compose ps
```

View application logs:

```bash
sudo docker compose logs -f api
```

Stop services:

```bash
sudo docker compose down
```

### Run Database Migrations

Apply database migrations:

```bash
sudo docker compose exec api alembic upgrade head

## 10. Run Tests

Run the automated test suite:

```bash
pytest -v tests/
```

## 11. Background Processing

Celery processes background tasks using Redis as the message broker.

The application uses background task processing for loan-related notifications without blocking the API request.

## 12. Caching and Monitoring

- Redis is used for caching and token blacklist management.
- Loan data cache is invalidated when relevant data changes.
- Structured JSON logging includes request IDs.
- Health and readiness endpoints monitor application dependencies.
- Prometheus metrics track application requests, errors and response duration.

## 13. Security Features

- JWT authentication
- Role-based access control
- Ownership validation
- Mass-assignment protection
- Password hashing
- Token revocation
- CORS allow-list
- Security response headers
- Environment-based secret management

---

**Project:** Bank Loan Application Management System

**Backend:** Python, FastAPI

**Database:** PostgreSQL

**Architecture:** REST API with background task processing and Redis caching
