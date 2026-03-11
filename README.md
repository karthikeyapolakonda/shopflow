# ShopFlow 🛒
> Production-grade e-commerce backend built with FastAPI + PostgreSQL

## Live Demo
- **API Docs:** https://shopflow-api.onrender.com/docs
- **Health:** https://shopflow-api.onrender.com/health

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.12 |
| Framework | FastAPI |
| Database | PostgreSQL 16 |
| DB Driver | asyncpg (async) |
| Auth | JWT + bcrypt |
| Deploy | Render + Docker |
| CI/CD | GitHub Actions |

---

## Features

- **Atomic order placement** — transactions prevent partial failures
- **Full-text product search** — GIN index, 847ms → 12ms
- **JWT auth** with role-based access (customer / seller / admin)
- **Row-level security** — sellers only see their own data
- **Revenue analytics** — window functions, customer tiers
- **Revenue leakage detection** — silent churn, ghost inventory
- **Seller health scoring** — auto-delisting via materialized views
- **Coupon race condition prevention** — SELECT FOR UPDATE

---

## Schema

```
categories ──► products ◄── users (as seller)
                  │
              order_items ◄── orders ◄── users (as buyer)
                                │
                             payments    coupons
                  │
               reviews ◄── users (as reviewer)
```

---

## Query Performance

| Query | Before Index | After Index |
|-------|-------------|-------------|
| Product search | 847ms | 12ms |
| Order history | 340ms | 8ms |
| Seller dashboard | 1200ms | 45ms |

---

## Local Setup

```bash
# 1. Clone
git clone https://github.com/you/shopflow
cd shopflow

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows

# 3. Install packages
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your database URL and JWT secret

# 5. Create database
psql -U postgres -c "CREATE DATABASE shopflow;"
psql -U postgres -d shopflow -f database/schema.sql
psql -U postgres -d shopflow -f database/seed.sql

# 6. Run
uvicorn app.main:app --reload

# 7. Open docs
# http://localhost:8000/docs
```

---

## Docker Setup (Easiest)

```bash
docker-compose up
# API: http://localhost:8000/docs
# PostgreSQL: localhost:5432
```

---

## API Endpoints

### Auth
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /auth/register | Create account |
| POST | /auth/login | Get JWT token |
| GET | /auth/me | Current user |

### Products
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /products | Search products |
| GET | /products/{id} | Get product |
| POST | /products | Create product (seller) |
| PATCH | /products/{id} | Update product (seller) |

### Orders
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /orders | Place order (atomic) |
| GET | /orders/me | My orders |
| GET | /orders/{id} | Order detail |

### Reviews
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /reviews/{product_id} | Write review |
| GET | /reviews/{product_id} | Get reviews |

### Analytics
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /analytics/dashboard | Seller dashboard |
| GET | /analytics/top-products | Best sellers |
| GET | /analytics/customer-tiers | CLV segments (admin) |
| GET | /analytics/revenue-leakage | Silent losses (admin) |

---

## Seed Credentials

| Email | Password | Role |
|-------|----------|------|
| rahul@gmail.com | password123 | customer |
| techzone@shop.com | password123 | seller |
| admin@shopflow.com | password123 | admin |

---

## Deploy to Render

1. Push to GitHub
2. Go to [render.com](https://render.com) → New Web Service
3. Connect your repo
4. Set environment variables:
   - `DATABASE_URL` — from Neon.tech
   - `JWT_SECRET` — any random string
   - `ENVIRONMENT` — production
5. Deploy ✅
