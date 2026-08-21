-- Demo schema for the Text-to-SQL Clarifier project.
-- Run this against a fresh Postgres database (docker-compose does this
-- automatically via the postgres image's /docker-entrypoint-initdb.d hook).

-- ============================================================
-- Schema
-- ============================================================

CREATE TABLE customers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    city VARCHAR(80),
    signup_date DATE NOT NULL
);

CREATE TABLE employees (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    role VARCHAR(80) NOT NULL,
    hire_date DATE NOT NULL
);

CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    category VARCHAR(80),
    price NUMERIC(10, 2) NOT NULL
);

CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    employee_id INTEGER REFERENCES employees(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL DEFAULT 1,
    total_amount NUMERIC(10, 2) NOT NULL,
    order_date DATE NOT NULL
);

CREATE TABLE payments (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    amount NUMERIC(10, 2) NOT NULL,
    method VARCHAR(40) NOT NULL,
    paid_at TIMESTAMP NOT NULL
);

-- ============================================================
-- Seed data
-- ============================================================

INSERT INTO customers (name, city, signup_date) VALUES
    ('Aarav Sharma', 'Mumbai', '2023-01-15'),
    ('Priya Nair', 'Bengaluru', '2023-02-20'),
    ('Rohan Mehta', 'Delhi', '2023-03-05'),
    ('Sneha Iyer', 'Chennai', '2022-11-10'),
    ('Karan Verma', 'Pune', '2023-06-18'),
    ('Ananya Das', 'Kolkata', '2023-04-25');

INSERT INTO employees (name, role, hire_date) VALUES
    ('Vikram Rao', 'Sales Executive', '2021-05-01'),
    ('Neha Kapoor', 'Sales Executive', '2022-01-10'),
    ('Arjun Singh', 'Sales Manager', '2020-08-15');

INSERT INTO products (name, category, price) VALUES
    ('Wireless Mouse', 'Electronics', 799.00),
    ('Mechanical Keyboard', 'Electronics', 3499.00),
    ('Office Chair', 'Furniture', 8999.00),
    ('Standing Desk', 'Furniture', 15999.00),
    ('Notebook Set', 'Stationery', 249.00);

INSERT INTO orders (customer_id, employee_id, product_id, quantity, total_amount, order_date) VALUES
    (1, 1, 2, 1, 3499.00, '2024-01-10'),
    (1, 1, 1, 2, 1598.00, '2024-02-14'),
    (2, 2, 3, 1, 8999.00, '2024-01-22'),
    (2, 2, 4, 1, 15999.00, '2024-03-01'),
    (3, 1, 5, 5, 1245.00, '2024-02-05'),
    (4, 3, 2, 1, 3499.00, '2023-12-20'),
    (4, 3, 3, 2, 17998.00, '2024-03-15'),
    (5, 2, 1, 3, 2397.00, '2024-01-30'),
    (6, 1, 4, 1, 15999.00, '2024-02-28'),
    (6, 1, 5, 2, 498.00, '2024-03-10');

INSERT INTO payments (order_id, amount, method, paid_at) VALUES
    (1, 3499.00, 'card', '2024-01-10 10:15:00'),
    (2, 1598.00, 'upi', '2024-02-14 14:30:00'),
    (3, 8999.00, 'card', '2024-01-22 09:00:00'),
    (4, 15999.00, 'card', '2024-03-01 16:45:00'),
    (5, 1245.00, 'upi', '2024-02-05 11:20:00'),
    (6, 3499.00, 'cash', '2023-12-20 13:00:00'),
    (7, 17998.00, 'card', '2024-03-15 17:10:00'),
    (8, 2397.00, 'upi', '2024-01-30 12:05:00'),
    (9, 15999.00, 'card', '2024-02-28 15:30:00'),
    (10, 498.00, 'cash', '2024-03-10 10:50:00');

-- ============================================================
-- Read-only role for the application to connect as
-- ============================================================
-- The application NEVER connects as the schema owner. It connects as this
-- role, which physically cannot execute INSERT/UPDATE/DELETE/DDL even if
-- every other layer of validation somehow failed. This is the actual
-- security boundary; app/utils/sql_guard.py is defense in depth on top of it.

DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'sql_readonly') THEN
        CREATE ROLE sql_readonly WITH LOGIN PASSWORD 'neon4224';
    END IF;
END
$$;

GRANT CONNECT ON DATABASE neondb TO sql_readonly;
GRANT USAGE ON SCHEMA public TO sql_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO sql_readonly;

-- Ensure any tables created in the future are also read-only for this role.
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO sql_readonly;
