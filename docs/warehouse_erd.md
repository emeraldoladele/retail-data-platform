
# Warehouse Entity Relationship Diagram

The warehouse uses a star-schema design consisting of three fact tables and three dimension tables. Dimension tables use warehouse-generated surrogate keys, while fact tables retain original source identifiers for traceability.

```mermaid
erDiagram
    dim_customer ||--o{ fact_orders : "customer_key"
    dim_customer ||--o{ fact_order_items : "customer_key"
    dim_customer ||--o{ fact_payments : "customer_key"

    dim_product ||--o{ fact_order_items : "product_key"

    dim_date ||--o{ fact_orders : "order_date_key"
    dim_date ||--o{ fact_order_items : "order_date_key"

    dim_customer {
        BIGINT customer_key PK
        INTEGER customer_id
        VARCHAR first_name
        VARCHAR last_name
        VARCHAR email
        VARCHAR phone
        DATE signup_date
        BOOLEAN is_active
    }

    dim_product {
        BIGINT product_key PK
        INTEGER product_id
        VARCHAR sku
        VARCHAR product_name
        INTEGER category_id
        VARCHAR category_name
        NUMERIC unit_price
        NUMERIC cost_price
        BOOLEAN is_active
    }

    dim_date {
        INTEGER date_key PK
        DATE full_date
        INTEGER day
        INTEGER month
        VARCHAR month_name
        INTEGER quarter
        INTEGER year
        INTEGER day_of_week
        VARCHAR day_name
        BOOLEAN is_weekend
    }

    fact_orders {
        BIGINT order_key PK
        INTEGER order_id
        BIGINT customer_key FK
        INTEGER order_date_key FK
        INTEGER shipping_address_id
        VARCHAR status
        NUMERIC total_amount
    }

    fact_order_items {
        BIGINT order_item_key PK
        INTEGER order_item_id
        INTEGER order_id
        BIGINT customer_key FK
        BIGINT product_key FK
        INTEGER order_date_key FK
        INTEGER quantity
        NUMERIC unit_price
        NUMERIC discount_pct
        NUMERIC gross_amount
        NUMERIC discount_amount
        NUMERIC net_amount
    }

    fact_payments {
        BIGINT payment_key PK
        INTEGER payment_id
        INTEGER order_id
        BIGINT customer_key FK
        INTEGER payment_date_key
        VARCHAR payment_method
        VARCHAR payment_status
        NUMERIC amount
        VARCHAR transaction_ref
        TIMESTAMP paid_at
    }
```

## Fact Table Grain

| Fact table | Grain |
|---|---|
| fact_orders | One row per order |
| fact_order_items | One row per order item |
| fact_payments | One row per payment attempt |

## Design Notes

1. Dimension tables use warehouse-generated surrogate keys.
2. Fact tables retain original source identifiers for traceability.
3. Dimension-to-fact relationships are modelled using surrogate keys.
4. Orders, order items and payment attempts remain separate to prevent double-counting.
5. Product category information is incorporated into `dim_product`.
6. The date dimension is generated using the order-date range. Payment dates outside that range may not have a matching date-dimension record.
