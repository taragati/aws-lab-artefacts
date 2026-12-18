CREATE DATABASE salesdb;

\c salesdb

CREATE SCHEMA IF NOT EXISTS analytics;

CREATE TABLE analytics.sales_summary (
    sales_month DATE,
    region VARCHAR(50),
    product_category VARCHAR(100),

    total_sales_records BIGINT,
    total_orders BIGINT,
    total_quantity BIGINT,

    gross_sales NUMERIC(18,2),
    total_discount NUMERIC(18,2),
    net_sales NUMERIC(18,2),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (sales_month, region, product_category)
);