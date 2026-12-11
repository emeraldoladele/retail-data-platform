dim_customer
Column	Purpose
customer_key    Warehouse-generated surrogate key using ROW_NUMBER()
customer_id	Original ID from the source database
first_name	Customer's first name
last_name	Customer's last name
email	Customer's email address
phone	Customer's phone number
signup_date	Date the customer registered
is_active	Whether the customer is active


dim_product
Column	Purpose
product_key     Warehouse-generated surrogate key using ROW_NUMBER()
product_id	Original product ID from the source
sku	Product stock-keeping unit
product_name	Product name
category_id	Original category ID
category_name	Name of the product category
category_description	Description of the category
unit_price	Current selling price
cost_price	Product cost price
is_active	Whether the product is active


dim_date
Column	Purpose
date_key	Warehouse-generated date key, usually in YYYYMMDD format
full_date	Actual calendar date
day	Day of the month
month	Month number (1-12)
month_name	Month name
quarter	Calendar quarter (1-4)
year	Calendar year
day_of_week	Day of the week
day_name	Name of the weekday
is_weekend	Whether the date falls on a weekend


fact_orders
Column	Purpose
order_key       Warehouse-generated surrogate key using ROW_NUMBER()
order_id	Original source order ID
customer_key	Links to dim_customer
order_date_key	Links to dim_date
shipping_address_id	Original shipping address ID
status	Order status
total_amount	Total amount recorded in the source orders table


fact_order_items
Column	Purpose
order_item_key  Warehouse-generated surrogate key using ROW_NUMBER()
order_item_id	Original source order-item ID
order_id	Original source order ID
customer_key	Links to dim_customer
product_key	Links to dim_product
order_date_key	Links to dim_date
quantity	Quantity of the product ordered
unit_price	Price per unit recorded for the order item
discount_pct	Discount percentage
gross_amount	Quantity multiplied by unit price, before discount
discount_amount	Monetary value of the discount
net_amount	Amount after discount


fact_payments
Column	Purpose
payment_key     Warehouse-generated surrogate key using ROW_NUMBER()
payment_id	Original source payment ID
order_id	Original source order ID
customer_key	Links to dim_customer
payment_date_key	Links to dim_date
payment_method	Payment method used
payment_status	Outcome of the payment attempt
amount	Amount associated with the payment attempt
transaction_ref	Original transaction reference
paid_at	Actual payment timestamp, where available

## Fact Table Grain

The grain of each fact table defines what one row represents.

| Fact Table | Grain |
|---|---|
| `fact_orders` | One row per order |
| `fact_order_items` | One row per order item |
| `fact_payments` | One row per payment attempt |

### Dimension Table Grain

| Dimension Table | Grain |
|---|---|
| `dim_customer` | One row per customer |
| `dim_product` | One row per product |
| `dim_date` | One row per calendar date within the order-date range in the source data |

The date dimension is generated from the minimum to maximum order dates available in the source orders table. Payment dates outside this range may not have a corresponding date dimension record.

### Surrogate Keys

The dimension and fact models generate warehouse surrogate keys using `ROW_NUMBER()` ordered by their respective source identifiers. Original source identifiers are retained in the models for traceability.
