WITH customer_spending AS (

    SELECT
        customer_key,
        SUM(amount) AS lifetime_value

    FROM {{ ref('fact_payments') }}

    WHERE LOWER(payment_status) = 'successful'

    GROUP BY customer_key

)

SELECT
    dc.customer_key,
    dc.customer_id,
    dc.first_name,
    dc.last_name,
    COALESCE(cs.lifetime_value, 0) AS lifetime_value,
    COALESCE(seg.segment_name, 'Bronze') AS customer_segment

FROM {{ ref('dim_customer') }} AS dc

LEFT JOIN customer_spending AS cs
    ON dc.customer_key = cs.customer_key

LEFT JOIN {{ ref('customer_segments') }} AS seg
    ON COALESCE(cs.lifetime_value, 0)
       BETWEEN seg.min_lifetime_value AND seg.max_lifetime_value