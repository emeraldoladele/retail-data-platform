SELECT
    address_id,
    customer_id,
    address_type,
    address_line,
    city,
    state,
    country,
    postal_code,
    is_default,
    created_at,
    updated_at
FROM {{ source('retail', 'addresses') }}