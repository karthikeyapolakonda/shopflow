-- ============================================================
-- ShopFlow — PostgreSQL Schema
-- Run this file to create the entire database structure
-- ============================================================

-- Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ── CATEGORIES ──────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS categories (
    id          SERIAL PRIMARY KEY,
    parent_id   INT REFERENCES categories(id) ON DELETE SET NULL,
    name        VARCHAR(100) NOT NULL,
    slug        VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- ── USERS ───────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id            BIGSERIAL PRIMARY KEY,
    email         VARCHAR(255) UNIQUE NOT NULL,
    full_name     VARCHAR(100) NOT NULL,
    password_hash TEXT NOT NULL,
    phone         VARCHAR(20),
    role          VARCHAR(20) DEFAULT 'customer'
                  CHECK (role IN ('customer', 'seller', 'admin')),
    is_active     BOOLEAN DEFAULT TRUE,
    metadata      JSONB DEFAULT '{}',
    created_at    TIMESTAMPTZ DEFAULT NOW(),
    updated_at    TIMESTAMPTZ DEFAULT NOW()
);

-- ── PRODUCTS ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS products (
    id           BIGSERIAL PRIMARY KEY,
    seller_id    BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id  INT NOT NULL REFERENCES categories(id),
    name         VARCHAR(300) NOT NULL,
    description  TEXT,
    price        NUMERIC(12, 2) NOT NULL CHECK (price > 0),
    stock_qty    INT DEFAULT 0 CHECK (stock_qty >= 0),
    tags         TEXT[] DEFAULT '{}',
    images       JSONB DEFAULT '[]',
    is_published BOOLEAN DEFAULT FALSE,
    created_at   TIMESTAMPTZ DEFAULT NOW(),
    updated_at   TIMESTAMPTZ DEFAULT NOW()
);

-- ── COUPONS ─────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS coupons (
    id           SERIAL PRIMARY KEY,
    code         VARCHAR(50) UNIQUE NOT NULL,
    discount_pct NUMERIC(5, 2) CHECK (discount_pct BETWEEN 0 AND 100),
    max_uses     INT DEFAULT 100,
    used_count   INT DEFAULT 0,
    expires_at   TIMESTAMPTZ,
    created_at   TIMESTAMPTZ DEFAULT NOW()
);

-- ── ORDERS ──────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS orders (
    id             BIGSERIAL PRIMARY KEY,
    user_id        BIGINT NOT NULL REFERENCES users(id),
    coupon_id      INT REFERENCES coupons(id),
    status         VARCHAR(30) DEFAULT 'pending'
                   CHECK (status IN ('pending','confirmed','shipped','delivered','cancelled','returned')),
    total_amount   NUMERIC(12, 2) NOT NULL,
    address        JSONB NOT NULL,
    created_at     TIMESTAMPTZ DEFAULT NOW(),
    updated_at     TIMESTAMPTZ DEFAULT NOW()
);

-- ── ORDER ITEMS ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS order_items (
    id          BIGSERIAL PRIMARY KEY,
    order_id    BIGINT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id  BIGINT NOT NULL REFERENCES products(id),
    quantity    INT NOT NULL CHECK (quantity > 0),
    unit_price  NUMERIC(12, 2) NOT NULL,
    subtotal    NUMERIC(12, 2) GENERATED ALWAYS AS (quantity * unit_price) STORED
);

-- ── PAYMENTS ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS payments (
    id         BIGSERIAL PRIMARY KEY,
    order_id   BIGINT UNIQUE NOT NULL REFERENCES orders(id),
    amount     NUMERIC(12, 2) NOT NULL,
    method     VARCHAR(30) CHECK (method IN ('UPI','Card','Wallet','NetBanking','COD')),
    status     VARCHAR(20) DEFAULT 'pending'
               CHECK (status IN ('pending','completed','failed','refunded')),
    paid_at    TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ── REVIEWS ─────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS reviews (
    id         BIGSERIAL PRIMARY KEY,
    user_id    BIGINT NOT NULL REFERENCES users(id),
    product_id BIGINT NOT NULL REFERENCES products(id),
    rating     INT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment    TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (user_id, product_id)   -- one review per user per product
);

-- ── INDEXES ─────────────────────────────────────────────────
CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email       ON users(email);
CREATE INDEX IF NOT EXISTS idx_orders_user              ON orders(user_id);
CREATE INDEX IF NOT EXISTS idx_orders_status            ON orders(status);
CREATE INDEX IF NOT EXISTS idx_order_items_order        ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_products_seller          ON products(seller_id);
CREATE INDEX IF NOT EXISTS idx_products_category        ON products(category_id);
CREATE INDEX IF NOT EXISTS idx_products_published       ON products(created_at) WHERE is_published = TRUE;

-- Full-text search index
CREATE INDEX IF NOT EXISTS idx_products_fts ON products
    USING GIN(to_tsvector('english', name || ' ' || COALESCE(description, '')));

-- ── SEED DATA ───────────────────────────────────────────────
INSERT INTO categories (name, slug, parent_id) VALUES
    ('Electronics',    'electronics',    NULL),
    ('Smartphones',    'smartphones',    1),
    ('Laptops',        'laptops',        1),
    ('Fashion',        'fashion',        NULL),
    ('Men''s Clothing','mens-clothing',  4),
    ('Books',          'books',          NULL),
    ('Programming',    'programming',    6)
ON CONFLICT DO NOTHING;

INSERT INTO coupons (code, discount_pct, max_uses, expires_at) VALUES
    ('SAVE10',     10.00, 500,  NOW() + INTERVAL '30 days'),
    ('FLASHSALE20',20.00, 100,  NOW() + INTERVAL '1 day'),
    ('BOOKS50',    50.00, 1000, NOW() + INTERVAL '90 days')
ON CONFLICT DO NOTHING;
