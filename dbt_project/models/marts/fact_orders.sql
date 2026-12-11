
SELECT
    ROW_NUMBER() OVER (ORDER BY o.order_id)::BIGINT AS order_key,
    o.order_id,
    dc.customer_key,
    dd.date_key AS order_date_key,
    o.shipping_address_id,
    o.status,
    o.total_amount
FROM {{ ref('stg_orders') }} AS o
LEFT JOIN {{ ref('dim_customer') }} AS dc
    ON o.customer_id = dc.customer_id
LEFT JOIN {{ ref('dim_date') }} AS dd
    ON o.order_date::DATE = dd.full_date
