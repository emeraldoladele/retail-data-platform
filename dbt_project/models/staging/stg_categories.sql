SELECT
    category_id,
    category_name,
    description,
    created_at,
    updated_at
FROM {{ source('retail', 'categories') }}