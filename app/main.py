from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.database import create_pool, close_pool
from app.routes import auth, products, orders, reviews, analytics


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_pool()
    yield
    await close_pool()


app = FastAPI(
    title="ShopFlow API",
    description="""
## ShopFlow — E-Commerce Backend

A production-grade e-commerce REST API built with **FastAPI** and **PostgreSQL**.

### Features
- 🔐 JWT Authentication with role-based access (customer / seller / admin)
- 🛒 Atomic order placement using PostgreSQL transactions
- 📦 Product management with full-text search (GIN index)
- ⭐ Reviews with purchase verification
- 📊 Seller analytics with window functions
- 🔒 Row-Level Security per seller
- 🚨 Revenue leakage detection

### Quick Start
1. `POST /auth/register` — create an account
2. `POST /auth/login` — get your JWT token
3. Click **Authorize** above and paste your token
4. Explore all routes!
    """,
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(auth.router)
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(reviews.router)
app.include_router(analytics.router)


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok", "service": "shopflow-api", "version": "1.0.0"}


@app.get("/", tags=["Health"])
async def root():
    return {
        "message": "Welcome to ShopFlow API",
        "docs": "/docs",
        "health": "/health",
    }
