{{
    config(
        materialized='incremental',
        unique_key='order_item_id'
    )
}}

SELECT
    order_item_id,
    order_id,
    product_id,
    quantity,
    unit_price,
    discount_pct,
    quantity * unit_price AS gross_amount,
    quantity * unit_price * discount_pct / 100 AS discount_amount,
    quantity * unit_price * (1 - discount_pct / 100) AS net_amount,
    updated_at

FROM {{ ref('stg_order_items') }}

{% if is_incremental() %}

WHERE updated_at >= (
    SELECT COALESCE(MAX(updated_at), '1900-01-01'::TIMESTAMP)
    FROM {{ this }}
)

{% endif %}