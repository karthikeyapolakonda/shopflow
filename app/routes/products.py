from fastapi import APIRouter, Depends, HTTPException, Query
from asyncpg import Connection
from typing import Optional
from decimal import Decimal
from app.database import get_db
from app.models.product import ProductCreate, ProductUpdate, ProductResponse
from app.middleware.auth import get_current_user, require_role

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("/")
async def search_products(
    q: Optional[str] = Query(None, description="Full-text search query"),
    category_id: Optional[int] = None,
    min_price: Optional[Decimal] = None,
    max_price: Optional[Decimal] = None,
    in_stock: bool = True,
    page: int = 1,
    page_size: int = 20,
    db: Connection = Depends(get_db),
):
    """Search and filter products with full-text search."""
    offset = (page - 1) * page_size
    conditions = ["p.is_published = TRUE"]
    params = []
    idx = 1

    if q:
        conditions.append(
            f"to_tsvector('english', p.name || ' ' || COALESCE(p.description,'')) "
            f"@@ plainto_tsquery('english', ${idx})"
        )
        params.append(q)
        idx += 1

    if category_id:
        conditions.append(f"p.category_id = ${idx}")
        params.append(category_id)
        idx += 1

    if min_price is not None:
        conditions.append(f"p.price >= ${idx}")
        params.append(min_price)
        idx += 1

    if max_price is not None:
        conditions.append(f"p.price <= ${idx}")
        params.append(max_price)
        idx += 1

    if in_stock:
        conditions.append("p.stock_qty > 0")

    where = " AND ".join(conditions)
    params.extend([page_size, offset])

    rows = await db.fetch(
        f"""
        SELECT p.*, u.full_name AS seller_name, c.name AS category_name
        FROM products p
        JOIN users u ON u.id = p.seller_id
        JOIN categories c ON c.id = p.category_id
        WHERE {where}
        ORDER BY p.created_at DESC
        LIMIT ${idx} OFFSET ${idx + 1}
        """,
        *params,
    )
    return [dict(r) for r in rows]


@router.get("/{product_id}")
async def get_product(product_id: int, db: Connection = Depends(get_db)):
    """Get a single product by ID."""
    row = await db.fetchrow(
        """
        SELECT p.*, u.full_name AS seller_name,
               c.name AS category_name,
               ROUND(AVG(r.rating), 1) AS avg_rating,
               COUNT(r.id) AS review_count
        FROM products p
        JOIN users u ON u.id = p.seller_id
        JOIN categories c ON c.id = p.category_id
        LEFT JOIN reviews r ON r.product_id = p.id
        WHERE p.id = $1 AND p.is_published = TRUE
        GROUP BY p.id, u.full_name, c.name
        """,
        product_id,
    )
    if not row:
        raise HTTPException(status_code=404, detail="Product not found")
    return dict(row)


@router.post("/", status_code=201)
async def create_product(
    data: ProductCreate,
    db: Connection = Depends(get_db),
    user=Depends(require_role("seller", "admin")),
):
    """Create a new product listing. Sellers only."""
    row = await db.fetchrow(
        """
        INSERT INTO products
            (seller_id, category_id, name, description, price, stock_qty, tags)
        VALUES ($1, $2, $3, $4, $5, $6, $7)
        RETURNING *
        """,
        user["id"],
        data.category_id,
        data.name,
        data.description,
        data.price,
        data.stock_qty,
        data.tags,
    )
    return dict(row)


@router.patch("/{product_id}")
async def update_product(
    product_id: int,
    data: ProductUpdate,
    db: Connection = Depends(get_db),
    user=Depends(require_role("seller", "admin")),
):
    """Update a product. Only the owning seller can update."""
    product = await db.fetchrow(
        "SELECT * FROM products WHERE id = $1 AND seller_id = $2",
        product_id,
        user["id"],
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found or not yours")

    updates = data.model_dump(exclude_none=True)
    if not updates:
        return dict(product)

    set_clauses = ", ".join(
        f"{key} = ${i + 2}" for i, key in enumerate(updates.keys())
    )
    values = list(updates.values())

    row = await db.fetchrow(
        f"UPDATE products SET {set_clauses} WHERE id = $1 RETURNING *",
        product_id,
        *values,
    )
    return dict(row)
