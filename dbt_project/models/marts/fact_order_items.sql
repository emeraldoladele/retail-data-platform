
SELECT
    ROW_NUMBER() OVER (ORDER BY oi.order_item_id)::BIGINT AS order_item_key,
    oi.order_item_id,
    oi.order_id,
    fo.customer_key,
    dp.product_key,
    fo.order_date_key,
    oi.quantity,
    oi.unit_price,
    oi.discount_pct,
    oi.quantity * oi.unit_price AS gross_amount,
    oi.quantity * oi.unit_price * (oi.discount_pct / 100.0) AS discount_amount,
    oi.quantity * oi.unit_price * (1 - oi.discount_pct / 100.0) AS net_amount
FROM {{ ref('stg_order_items') }} AS oi
LEFT JOIN {{ ref('fact_orders') }} AS fo
    ON oi.order_id = fo.order_id
LEFT JOIN {{ ref('dim_product') }} AS dp
    ON oi.product_id = dp.product_id
