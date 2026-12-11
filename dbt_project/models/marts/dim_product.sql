
SELECT
    ROW_NUMBER() OVER (ORDER BY p.product_id)::BIGINT AS product_key,
    p.product_id,
    p.sku,
    p.product_name,
    p.category_id,
    c.category_name,
    c.description AS category_description,
    p.unit_price,
    p.cost_price,
    p.is_active
FROM {{ ref('stg_products') }} AS p
LEFT JOIN {{ ref('stg_categories') }} AS c
    ON p.category_id = c.category_id
