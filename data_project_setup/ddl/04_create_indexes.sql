-- Query-performance indexes for the raw source tables.
CREATE INDEX IF NOT EXISTS ix_orders_updated_at ON raw.orders(updated_at);
CREATE INDEX IF NOT EXISTS ix_orders_customer_id ON raw.orders(customer_id);
CREATE INDEX IF NOT EXISTS ix_orders_restaurant_id ON raw.orders(restaurant_id);
CREATE INDEX IF NOT EXISTS ix_food_items_restaurant_id ON raw.food_items(restaurant_id);
