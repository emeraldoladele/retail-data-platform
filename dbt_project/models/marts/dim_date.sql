
WITH date_range AS (
    SELECT
        MIN(order_date::DATE) AS start_date,
        MAX(order_date::DATE) AS end_date
    FROM {{ ref('stg_orders') }}
),

calendar AS (
    SELECT
        GENERATE_SERIES(
            start_date,
            end_date,
            INTERVAL '1 day'
        )::DATE AS full_date
    FROM date_range
)

SELECT
    TO_CHAR(full_date, 'YYYYMMDD')::INTEGER AS date_key,
    full_date,
    EXTRACT(DAY FROM full_date)::INTEGER AS day,
    EXTRACT(MONTH FROM full_date)::INTEGER AS month,
    TO_CHAR(full_date, 'FMMonth') AS month_name,
    EXTRACT(QUARTER FROM full_date)::INTEGER AS quarter,
    EXTRACT(YEAR FROM full_date)::INTEGER AS year,
    EXTRACT(ISODOW FROM full_date)::INTEGER AS day_of_week,
    TO_CHAR(full_date, 'FMDay') AS day_name,
    EXTRACT(ISODOW FROM full_date) IN (6, 7) AS is_weekend
FROM calendar
