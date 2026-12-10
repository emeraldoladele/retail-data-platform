# Warehouse Table Relationships

## 1. Dimension-to-Fact Relationships

### dim_customer
- Primary key: customer_key
- Referenced by:
  - fact_orders.customer_key
  - fact_order_items.customer_key
  - fact_payments.customer_key

### dim_product
- Primary key: product_key
- Referenced by:
  - fact_order_items.product_key

### dim_date
- Primary key: date_key
- Referenced by:
  - fact_orders.order_date_key
  - fact_order_items.order_date_key
  - fact_payments.payment_date_key

## 2. Fact Table Identifiers

- fact_orders: order_key
- fact_order_items: order_item_key
- fact_payments: payment_key

## 3. Relationship Rules

1. Each dimension has a primary key.
2. Fact tables reference dimension primary keys through foreign keys.
3. One dimension record can be associated with many fact records.
4. Each fact table maintains its agreed grain.
5. Original source identifiers are retained for traceability.
6. Separate fact tables prevent payment attempts and order items from multiplying order-level records.