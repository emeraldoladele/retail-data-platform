SELECT
    product_id,
    category_id,
    sku,
    product_name,
    unit_price,
    cost_price,
    is_active
FROM {{ source('retail', 'products') }}