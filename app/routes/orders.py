from fastapi import APIRouter, Depends, HTTPException
from asyncpg import Connection
from app.database import get_db
from app.models.order import OrderCreate, OrderResponse
from app.middleware.auth import get_current_user

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("/", status_code=201)
async def place_order(
    data: OrderCreate,
    db: Connection = Depends(get_db),
    user=Depends(get_current_user),
):
    """
    Place an order — fully atomic transaction.
    Steps: validate coupon → lock stock → create order
           → insert items → deduct stock → update coupon
    """
    async with db.transaction():

        # Step 1: Validate and lock coupon row (prevents race condition)
        coupon = None
        if data.coupon_code:
            coupon = await db.fetchrow(
                """
                SELECT * FROM coupons
                WHERE code = $1
                  AND (expires_at IS NULL OR expires_at > NOW())
                  AND used_count < max_uses
                FOR UPDATE
                """,
                data.coupon_code,
            )
            if not coupon:
                raise HTTPException(
                    status_code=400, detail="Coupon is invalid or fully redeemed"
                )

        # Step 2: Validate stock for every item (lock rows)
        validated_items = []
        for item in data.items:
            product = await db.fetchrow(
                """
                SELECT id, price, stock_qty, name
                FROM products
                WHERE id = $1 AND is_published = TRUE
                FOR UPDATE
                """,
                item.product_id,
            )
            if not product:
                raise HTTPException(
                    status_code=404,
                    detail=f"Product {item.product_id} not found",
                )
            if product["stock_qty"] < item.quantity:
                raise HTTPException(
                    status_code=400,
                    detail=f"Only {product['stock_qty']} units available for '{product['name']}'",
                )
            validated_items.append((item, product))

        # Step 3: Calculate totals
        gross_total = sum(
            item.quantity * item.unit_price for item, _ in validated_items
        )
        discount = (
            gross_total * (coupon["discount_pct"] / 100) if coupon else 0
        )
        final_total = gross_total - discount

        # Step 4: Create order record
        order = await db.fetchrow(
            """
            INSERT INTO orders (user_id, coupon_id, status, total_amount, address)
            VALUES ($1, $2, 'confirmed', $3, $4::jsonb)
            RETURNING *
            """,
            user["id"],
            coupon["id"] if coupon else None,
            final_total,
            str(data.address.model_dump()).replace("'", '"'),
        )

        # Step 5: Insert order items
        for item, _ in validated_items:
            await db.execute(
                """
                INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                VALUES ($1, $2, $3, $4)
                """,
                order["id"],
                item.product_id,
                item.quantity,
                item.unit_price,
            )

        # Step 6: Deduct stock
        for item, _ in validated_items:
            await db.execute(
                "UPDATE products SET stock_qty = stock_qty - $1 WHERE id = $2",
                item.quantity,
                item.product_id,
            )

        # Step 7: Increment coupon usage
        if coupon:
            await db.execute(
                "UPDATE coupons SET used_count = used_count + 1 WHERE id = $1",
                coupon["id"],
            )

    return {
        "order_id": order["id"],
        "status": "confirmed",
        "gross_total": float(gross_total),
        "discount": float(discount),
        "final_total": float(final_total),
        "coupon_applied": coupon["code"] if coupon else None,
    }


@router.get("/me")
async def my_orders(
    db: Connection = Depends(get_db),
    user=Depends(get_current_user),
):
    """Get all orders for the currently logged-in user."""
    rows = await db.fetch(
        """
        SELECT o.*,
               json_agg(json_build_object(
                   'product_id', oi.product_id,
                   'product_name', p.name,
                   'quantity', oi.quantity,
                   'unit_price', oi.unit_price,
                   'subtotal', oi.subtotal
               )) AS items
        FROM orders o
        JOIN order_items oi ON oi.order_id = o.id
        JOIN products p ON p.id = oi.product_id
        WHERE o.user_id = $1
        GROUP BY o.id
        ORDER BY o.created_at DESC
        """,
        user["id"],
    )
    return [dict(r) for r in rows]


@router.get("/{order_id}")
async def get_order(
    order_id: int,
    db: Connection = Depends(get_db),
    user=Depends(get_current_user),
):
    """Get a specific order by ID."""
    row = await db.fetchrow(
        """
        SELECT o.*,
               json_agg(json_build_object(
                   'product_id', oi.product_id,
                   'product_name', p.name,
                   'quantity', oi.quantity,
                   'subtotal', oi.subtotal
               )) AS items
        FROM orders o
        JOIN order_items oi ON oi.order_id = o.id
        JOIN products p ON p.id = oi.product_id
        WHERE o.id = $1 AND o.user_id = $2
        GROUP BY o.id
        """,
        order_id,
        user["id"],
    )
    if not row:
        raise HTTPException(status_code=404, detail="Order not found")
    return dict(row)
