SELECT
    order_id,
    customer_id,
    shipping_address_id,
    order_date,
    CASE
    WHEN LOWER(status) IN ('complete', 'completed') THEN 'completed'
    ELSE LOWER(status)
END AS status,
    total_amount,
    created_at,
    updated_at
FROM {{ source('retail', 'orders') }}