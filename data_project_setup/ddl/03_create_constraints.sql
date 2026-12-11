-- Idempotently add primary and foreign keys to raw source tables.
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'customers_pkey' AND conrelid = 'raw.customers'::regclass) THEN
    ALTER TABLE raw.customers ADD CONSTRAINT customers_pkey PRIMARY KEY (customer_id);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'restaurants_pkey' AND conrelid = 'raw.restaurants'::regclass) THEN
    ALTER TABLE raw.restaurants ADD CONSTRAINT restaurants_pkey PRIMARY KEY (restaurant_id);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'food_items_pkey' AND conrelid = 'raw.food_items'::regclass) THEN
    ALTER TABLE raw.food_items ADD CONSTRAINT food_items_pkey PRIMARY KEY (food_item_id);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'orders_pkey' AND conrelid = 'raw.orders'::regclass) THEN
    ALTER TABLE raw.orders ADD CONSTRAINT orders_pkey PRIMARY KEY (order_id);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'food_items_restaurant_id_fkey' AND conrelid = 'raw.food_items'::regclass) THEN
    ALTER TABLE raw.food_items ADD CONSTRAINT food_items_restaurant_id_fkey FOREIGN KEY (restaurant_id) REFERENCES raw.restaurants(restaurant_id);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'orders_customer_id_fkey' AND conrelid = 'raw.orders'::regclass) THEN
    ALTER TABLE raw.orders ADD CONSTRAINT orders_customer_id_fkey FOREIGN KEY (customer_id) REFERENCES raw.customers(customer_id);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'orders_restaurant_id_fkey' AND conrelid = 'raw.orders'::regclass) THEN
    ALTER TABLE raw.orders ADD CONSTRAINT orders_restaurant_id_fkey FOREIGN KEY (restaurant_id) REFERENCES raw.restaurants(restaurant_id);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'orders_food_item_id_fkey' AND conrelid = 'raw.orders'::regclass) THEN
    ALTER TABLE raw.orders ADD CONSTRAINT orders_food_item_id_fkey FOREIGN KEY (food_item_id) REFERENCES raw.food_items(food_item_id);
  END IF;
END $$;
