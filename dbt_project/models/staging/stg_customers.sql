
SELECT
    customer_id,
    first_name,
    last_name,
    email,
    phone,
    signup_date,
    is_active,
    created_at,
    updated_at
FROM {{ source('retail', 'customers') }}
