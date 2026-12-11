SELECT
    ROW_NUMBER() OVER (ORDER BY customer_id)::BIGINT AS customer_key,
    customer_id,
    first_name,
    last_name,
    email,
    phone,
    signup_date,
    is_active
FROM {{ ref('stg_customers') }}