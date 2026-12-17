CREATE SCHEMA IF NOT EXISTS ecommerce;

CREATE TABLE ecommerce.customers (
  customer_id BIGINT PRIMARY KEY,
  email VARCHAR(255) NOT NULL UNIQUE,
  first_name VARCHAR(100) NOT NULL,
  last_name VARCHAR(100) NOT NULL,
  phone VARCHAR(20),
  address_line VARCHAR(255),
  city VARCHAR(100),
  state VARCHAR(100),
  country VARCHAR(100),
  created_at DATE,
  status VARCHAR(20)
);

CREATE TABLE ecommerce.products (
  product_id BIGINT PRIMARY KEY,
  product_name VARCHAR(255) NOT NULL,
  category VARCHAR(100),
  brand VARCHAR(100),
  sku VARCHAR(30) NOT NULL UNIQUE,
  unit_price NUMERIC(12,2),
  stock_quantity INTEGER,
  status VARCHAR(20)
);

CREATE TABLE ecommerce.customer_orders (
  order_id BIGINT PRIMARY KEY,
  customer_id BIGINT NOT NULL REFERENCES ecommerce.customers(customer_id),
  product_id BIGINT NOT NULL REFERENCES ecommerce.products(product_id),
  order_date DATE,
  quantity INTEGER,
  unit_price NUMERIC(12,2),
  discount_amount NUMERIC(12,2),
  tax_amount NUMERIC(12,2),
  order_total NUMERIC(12,2),
  order_status VARCHAR(20)
);

CREATE TABLE ecommerce.order_invoice (
  invoice_id BIGINT PRIMARY KEY,
  order_id BIGINT NOT NULL UNIQUE REFERENCES ecommerce.customer_orders(order_id),
  invoice_number VARCHAR(30) NOT NULL UNIQUE,
  invoice_date DATE,
  invoice_amount NUMERIC(12,2),
  payment_status VARCHAR(20),
  payment_method VARCHAR(30)
);


ALTER TABLE ecommerce.customer_orders
DROP CONSTRAINT IF EXISTS customer_orders_customer_id_fkey;

ALTER TABLE ecommerce.customer_orders
DROP CONSTRAINT IF EXISTS customer_orders_product_id_fkey;

ALTER TABLE ecommerce.order_invoice
DROP CONSTRAINT IF EXISTS order_invoice_order_id_fkey;