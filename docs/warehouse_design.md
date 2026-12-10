# Warehouse Design Decisions

## 1. Overview

The warehouse will use a star-schema design consisting of three fact tables and three dimension tables.

## 2. Fact Tables and Grain

| Fact Table | Grain |
|---|---|
| fact_orders | One row per order |
| fact_order_items | One row per order item |
| fact_payments | One row per payment attempt |

## 3. Dimension Tables

| Dimension Table | Description |
|---|---|
| dim_customer | Customer information |
| dim_product | Product information, including category details |
| dim_date | Calendar and date attributes |

## 4. Design Decisions

1. Each dimension table will have a warehouse-generated surrogate key.
2. Original source identifiers will be retained for traceability.
3. Orders, order items and payment attempts will be stored in separate fact tables to prevent double-counting.
4. Payment attempts will remain separate, even when an order has multiple attempts.
5. Data-quality anomalies identified in the source will be documented and handled transparently during transformation.
6. Product category information will be incorporated into dim_product.