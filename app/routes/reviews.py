from fastapi import APIRouter, Depends, HTTPException
from asyncpg import Connection
from app.database import get_db
from app.models.review import ReviewCreate, ReviewResponse
from app.middleware.auth import get_current_user

router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.post("/{product_id}", response_model=ReviewResponse, status_code=201)
async def create_review(
    product_id: int,
    data: ReviewCreate,
    db: Connection = Depends(get_db),
    user=Depends(get_current_user),
):
    """
    Leave a review for a product.
    One review per user per product (enforced by UNIQUE constraint).
    """
    # Check product exists
    product = await db.fetchrow(
        "SELECT id FROM products WHERE id = $1 AND is_published = TRUE", product_id
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Check user actually bought this product
    purchased = await db.fetchrow(
        """
        SELECT 1 FROM order_items oi
        JOIN orders o ON o.id = oi.order_id
        WHERE oi.product_id = $1
          AND o.user_id = $2
          AND o.status = 'delivered'
        """,
        product_id,
        user["id"],
    )
    if not purchased:
        raise HTTPException(
            status_code=403,
            detail="You can only review products you have purchased and received",
        )

    try:
        row = await db.fetchrow(
            """
            INSERT INTO reviews (user_id, product_id, rating, comment)
            VALUES ($1, $2, $3, $4)
            RETURNING *
            """,
            user["id"],
            product_id,
            data.rating,
            data.comment,
        )
    except Exception:
        raise HTTPException(
            status_code=409, detail="You have already reviewed this product"
        )

    return dict(row)


@router.get("/{product_id}")
async def get_product_reviews(
    product_id: int,
    page: int = 1,
    page_size: int = 10,
    db: Connection = Depends(get_db),
):
    """Get all reviews for a product."""
    rows = await db.fetch(
        """
        SELECT r.*, u.full_name AS reviewer_name
        FROM reviews r
        JOIN users u ON u.id = r.user_id
        WHERE r.product_id = $1
        ORDER BY r.created_at DESC
        LIMIT $2 OFFSET $3
        """,
        product_id,
        page_size,
        (page - 1) * page_size,
    )
    return [dict(r) for r in rows]
