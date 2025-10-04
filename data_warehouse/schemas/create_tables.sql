-- Create Users table
CREATE TABLE IF NOT EXISTS dim_users (
    user_id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(100),
    country VARCHAR(100),
    account_age_days INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create Products table
CREATE TABLE IF NOT EXISTS dim_products (
    product_id SERIAL PRIMARY KEY,
    product_name VARCHAR(255) NOT NULL,
    category VARCHAR(100),
    price DECIMAL(10, 2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create Time table
CREATE TABLE IF NOT EXISTS dim_time (
    time_id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP NOT NULL,
    hour INTEGER,
    day INTEGER,
    month INTEGER,
    year INTEGER,
    day_of_week INTEGER,
    is_weekend BOOLEAN,
    is_holiday BOOLEAN DEFAULT FALSE
);

-- Create Transactions table
CREATE TABLE IF NOT EXISTS fact_transactions (
    transaction_id VARCHAR(100) PRIMARY KEY,
    user_id INTEGER REFERENCES dim_users(user_id),
    product_id INTEGER REFERENCES dim_products(product_id),
    time_id INTEGER REFERENCES dim_time(time_id),
    amount DECIMAL(10, 2) NOT NULL,
    quantity INTEGER DEFAULT 1,
    payment_method VARCHAR(50),
    device_type VARCHAR(50),
    ip_address VARCHAR(45),
    is_fraud BOOLEAN DEFAULT FALSE,
    fraud_score FLOAT DEFAULT 0.0,
    processing_time FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Add sample products
INSERT INTO dim_products (product_name, category, price) VALUES
    ('iPhone 14', 'Electronics', 999.99),
    ('MacBook Pro', 'Electronics', 2499.99),
    ('AirPods', 'Electronics', 199.99),
    ('Nike Shoes', 'Fashion', 129.99),
    ('Yoga Mat', 'Sports', 39.99),
    ('Coffee Maker', 'Home', 89.99),
    ('Book', 'Education', 19.99),
    ('Watch', 'Fashion', 299.99)
ON CONFLICT DO NOTHING;