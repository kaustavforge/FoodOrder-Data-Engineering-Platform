-- Source entities. All FoodOrder operational source tables belong to raw.
CREATE TABLE IF NOT EXISTS raw.customers (
  customer_id VARCHAR(32) NOT NULL,
  first_name VARCHAR(100),
  last_name VARCHAR(100),
  email VARCHAR(255),
  phone VARCHAR(40),
  city VARCHAR(100),
  state VARCHAR(100),
  customer_segment VARCHAR(30),
  registration_date DATE,
  updated_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS raw.restaurants (
  restaurant_id VARCHAR(32) NOT NULL,
  restaurant_name VARCHAR(200),
  cuisine_type VARCHAR(80),
  city VARCHAR(100),
  state VARCHAR(100),
  restaurant_rating NUMERIC(3,1),
  is_active BOOLEAN,
  updated_at TIMESTAMP NOT NULL,
  CHECK (restaurant_rating IS NULL OR restaurant_rating BETWEEN 0 AND 5)
);

CREATE TABLE IF NOT EXISTS raw.food_items (
  food_item_id VARCHAR(32) NOT NULL,
  restaurant_id VARCHAR(32) NOT NULL,
  item_name VARCHAR(200),
  category VARCHAR(80),
  unit_price NUMERIC(12,2),
  is_vegetarian BOOLEAN,
  is_available BOOLEAN,
  updated_at TIMESTAMP NOT NULL,
  CHECK (unit_price IS NULL OR unit_price >= 0)
);

CREATE TABLE IF NOT EXISTS raw.orders (
  order_id VARCHAR(40) NOT NULL,
  customer_id VARCHAR(32) NOT NULL,
  restaurant_id VARCHAR(32) NOT NULL,
  food_item_id VARCHAR(32) NOT NULL,
  order_timestamp TIMESTAMP NOT NULL,
  quantity INTEGER NOT NULL,
  unit_price NUMERIC(12,2) NOT NULL,
  discount_amount NUMERIC(12,2) NOT NULL DEFAULT 0,
  tax_amount NUMERIC(12,2) NOT NULL DEFAULT 0,
  delivery_fee NUMERIC(12,2) NOT NULL DEFAULT 0,
  payment_method VARCHAR(30),
  order_status VARCHAR(30) NOT NULL,
  delivery_timestamp TIMESTAMP,
  customer_rating NUMERIC(2,1),
  updated_at TIMESTAMP NOT NULL,
  CHECK (quantity > 0),
  CHECK (unit_price >= 0),
  CHECK (discount_amount >= 0),
  CHECK (tax_amount >= 0),
  CHECK (delivery_fee >= 0),
  CHECK (discount_amount <= quantity * unit_price),
  CHECK (customer_rating IS NULL OR customer_rating BETWEEN 1 AND 5),
  CHECK (order_status IN ('DELIVERED','CANCELLED','PENDING'))
);
