
SELECT
    ROW_NUMBER() OVER (ORDER BY p.payment_id)::BIGINT AS payment_key,
    p.payment_id,
    p.order_id,
    fo.customer_key,
    TO_CHAR(
        COALESCE(p.paid_at, p.created_at)::DATE,
        'YYYYMMDD'
    )::INTEGER AS payment_date_key,
    p.payment_method,
    p.payment_status,
    p.amount,
    p.transaction_ref,
    p.paid_at
FROM {{ ref('stg_payments') }} AS p
LEFT JOIN {{ ref('fact_orders') }} AS fo
    ON p.order_id = fo.order_id
