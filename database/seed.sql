-- ============================================================
-- ShopFlow — Sample Seed Data
-- Run AFTER schema.sql
-- Password for all users: "password123"
-- ============================================================

-- Users (sellers + customers)
INSERT INTO users (email, full_name, password_hash, role) VALUES
    ('techzone@shop.com',   'TechZone',   '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4QWzMkc6ZW', 'seller'),
    ('fashionhub@shop.com', 'FashionHub', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4QWzMkc6ZW', 'seller'),
    ('rahul@gmail.com',     'Rahul K',    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4QWzMkc6ZW', 'customer'),
    ('priya@gmail.com',     'Priya S',    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4QWzMkc6ZW', 'customer'),
    ('admin@shopflow.com',  'Admin',      '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4QWzMkc6ZW', 'admin')
ON CONFLICT DO NOTHING;

-- Products
INSERT INTO products (seller_id, category_id, name, description, price, stock_qty, tags, is_published)
SELECT
    u.id, 2,
    'iPhone 15 128GB',
    'Latest Apple iPhone with A16 Bionic chip, 48MP camera, and Dynamic Island.',
    79999.00, 50,
    ARRAY['apple','smartphone','ios'],
    TRUE
FROM users u WHERE u.email = 'techzone@shop.com'
ON CONFLICT DO NOTHING;

INSERT INTO products (seller_id, category_id, name, description, price, stock_qty, tags, is_published)
SELECT
    u.id, 3,
    'MacBook Air M2',
    'Apple MacBook Air with M2 chip. Thin, light, incredibly fast.',
    149999.00, 20,
    ARRAY['apple','laptop','macos'],
    TRUE
FROM users u WHERE u.email = 'techzone@shop.com'
ON CONFLICT DO NOTHING;

INSERT INTO products (seller_id, category_id, name, description, price, stock_qty, tags, is_published)
SELECT
    u.id, 5,
    'Nike Dri-FIT Tee',
    'Lightweight, breathable Nike Dri-FIT training t-shirt.',
    2499.00, 200,
    ARRAY['nike','tshirt','sportswear'],
    TRUE
FROM users u WHERE u.email = 'fashionhub@shop.com'
ON CONFLICT DO NOTHING;
