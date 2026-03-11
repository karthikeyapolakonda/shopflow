from fastapi import APIRouter, Depends, HTTPException
from asyncpg import Connection
from app.database import get_db
from app.models.user import UserRegister, UserLogin, TokenResponse, UserResponse
from app.middleware.auth import hash_password, verify_password, create_token

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(data: UserRegister, db: Connection = Depends(get_db)):
    """Register a new user account."""
    existing = await db.fetchrow(
        "SELECT id FROM users WHERE email = $1", data.email
    )
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed = hash_password(data.password)

    user = await db.fetchrow(
        """
        INSERT INTO users (email, full_name, password_hash, phone)
        VALUES ($1, $2, $3, $4)
        RETURNING id, email, full_name, role, is_active, created_at
        """,
        data.email,
        data.full_name,
        hashed,
        data.phone,
    )
    return dict(user)


@router.post("/login", response_model=TokenResponse)
async def login(data: UserLogin, db: Connection = Depends(get_db)):
    """Login and receive a JWT token."""
    user = await db.fetchrow(
        "SELECT * FROM users WHERE email = $1 AND is_active = TRUE", data.email
    )

    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_token({"sub": str(user["id"]), "role": user["role"]})

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": dict(user),
    }


@router.get("/me", response_model=UserResponse)
async def get_me(db: Connection = Depends(get_db),
                 user=Depends(__import__("app.middleware.auth", fromlist=["get_current_user"]).get_current_user)):
    """Get current logged-in user profile."""
    return user
