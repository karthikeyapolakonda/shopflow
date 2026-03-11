from fastapi import APIRouter, Depends
from asyncpg import Connection
from app.database import get_db
from app.middleware.auth import require_role

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/dashboard")
async def seller_dashboard(
    db: Connection = Depends(get_db),
    user=Depends(require_role("seller", "admin")),
):
    """Seller's personal revenue and performance dashboard."""
    row = await db.fetchrow(
        """
        SELECT
            COUNT(DISTINCT o.id)            AS total_orders,
            COALESCE(SUM(oi.subtotal), 0)   AS total_revenue,
            COALESCE(ROUND(AVG(r.rating), 2), 0) AS avg_rating,
            COUNT(DISTINCT p.id)            AS total_products,
            COUNT(DISTINCT oi.order_id)     AS orders_with_my_products
        FROM users u
        LEFT JOIN products p   ON p.seller_id = u.id
        LEFT JOIN order_items oi ON oi.product_id = p.id
        LEFT JOIN orders o     ON o.id = oi.order_id AND o.status != 'cancelled'
        LEFT JOIN reviews r    ON r.product_id = p.id
        WHERE u.id = $1
        """,
        user["id"],
    )
    return dict(row)


@router.get("/top-products")
async def top_products(
    db: Connection = Depends(get_db),
    user=Depends(require_role("seller", "admin")),
):
    """Top 10 best-selling products by revenue."""
    rows = await db.fetch(
        """
        SELECT
            p.name,
            p.price,
            SUM(oi.quantity)                              AS units_sold,
            SUM(oi.subtotal)                              AS revenue,
            ROUND(AVG(r.rating), 1)                       AS avg_rating,
            RANK() OVER (ORDER BY SUM(oi.subtotal) DESC)  AS revenue_rank
        FROM products p
        JOIN order_items oi ON oi.product_id = p.id
        JOIN orders o       ON o.id = oi.order_id AND o.status != 'cancelled'
        LEFT JOIN reviews r ON r.product_id = p.id
        WHERE p.seller_id = $1
        GROUP BY p.id, p.name, p.price
        ORDER BY revenue DESC
        LIMIT 10
        """,
        user["id"],
    )
    return [dict(r) for r in rows]


@router.get("/revenue-leakage")
async def revenue_leakage(
    db: Connection = Depends(get_db),
    user=Depends(require_role("admin")),
):
    """Detect silent revenue losses across the platform. Admin only."""
    rows = await db.fetch(
        """
        SELECT
            'silent_churn'                    AS leakage_type,
            COUNT(*)                          AS affected_users,
            COALESCE(SUM(lifetime_value), 0)  AS revenue_at_risk,
            'Send win-back campaign'          AS recommendation
        FROM (
            SELECT u.id, SUM(o.total_amount) AS lifetime_value
            FROM users u
            JOIN orders o ON o.user_id = u.id
            WHERE o.status = 'delivered'
            GROUP BY u.id
            HAVING SUM(o.total_amount) > 10000
               AND MAX(o.created_at) < NOW() - INTERVAL '90 days'
        ) churned
        """
    )
    return [dict(r) for r in rows]


@router.get("/customer-tiers")
async def customer_tiers(
    db: Connection = Depends(get_db),
    user=Depends(require_role("admin")),
):
    """Customer lifetime value segmentation. Admin only."""
    rows = await db.fetch(
        """
        SELECT
            u.full_name,
            u.email,
            COUNT(DISTINCT o.id)          AS total_orders,
            SUM(o.total_amount)           AS lifetime_value,
            ROUND(AVG(o.total_amount), 0) AS avg_order_value,
            CASE
                WHEN SUM(o.total_amount) > 100000 THEN 'PLATINUM'
                WHEN SUM(o.total_amount) >  50000 THEN 'GOLD'
                WHEN SUM(o.total_amount) >  10000 THEN 'SILVER'
                ELSE                                   'BRONZE'
            END AS tier
        FROM users u
        JOIN orders o ON o.user_id = u.id
        WHERE o.status = 'delivered'
        GROUP BY u.id, u.full_name, u.email
        ORDER BY lifetime_value DESC
        LIMIT 50
        """
    )
    return [dict(r) for r in rows]
