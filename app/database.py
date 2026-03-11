import asyncpg
from app.config import settings

pool: asyncpg.Pool = None


async def create_pool():
    global pool
    pool = await asyncpg.create_pool(
        dsn=settings.DATABASE_URL,
        min_size=2,
        max_size=10,
        command_timeout=60,
        ssl="require" if settings.ENVIRONMENT == "production" else None,
    )
    print("✅ Database pool created")


async def close_pool():
    global pool
    if pool:
        await pool.close()
        print("❌ Database pool closed")


async def get_db():
    """Dependency — injects a DB connection into any route."""
    async with pool.acquire() as conn:
        yield conn
