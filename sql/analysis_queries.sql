
-- BUSINESS QUESTION 1:
-- What is the monthly revenue, and how does it compare
-- with the previous month?

WITH monthly_revenue AS (

    SELECT
        d.year,
        d.month,
        d.month_name,
        SUM(p.amount) AS revenue

    FROM analytics.fact_payments AS p

    INNER JOIN analytics.dim_date AS d
        ON p.payment_date_key = d.date_key

    WHERE LOWER(p.payment_status) = 'successful'

    GROUP BY
        d.year,
        d.month,
        d.month_name
),

revenue_comparison AS (

    SELECT
        year,
        month,
        month_name,
        revenue,

        LAG(revenue) OVER (
            ORDER BY year, month
        ) AS previous_month_revenue

    FROM monthly_revenue
)

SELECT
    year,
    month,
    month_name,
    ROUND(revenue::NUMERIC, 2) AS monthly_revenue,
    ROUND(previous_month_revenue::NUMERIC, 2)
        AS previous_month_revenue,

    ROUND(
        (revenue - previous_month_revenue)::NUMERIC,
        2
    ) AS revenue_difference,

    ROUND(
        (
            (revenue - previous_month_revenue)
            / NULLIF(previous_month_revenue, 0) * 100
        )::NUMERIC,
        2
    ) AS percentage_change

FROM revenue_comparison

ORDER BY year, month;
-- Interpretation:
-- Successful-payment revenue fluctuated throughout the year.
-- October recorded the highest revenue of NGN 8,896,955,
-- while November declined by 25.84% compared with October.


-- BUSINESS QUESTION 2:
-- What are the top five products by revenue within each category?

WITH product_revenue AS (
    SELECT
        dp.category_name,
        dp.product_name,
        SUM(
            foi.quantity
            * foi.unit_price
            * (1 - foi.discount_pct / 100)
        ) AS total_revenue
    FROM analytics.fact_order_items AS foi
    INNER JOIN analytics.dim_product AS dp
        ON foi.product_key = dp.product_key
    GROUP BY
        dp.category_name,
        dp.product_name
),
ranked_products AS (
    SELECT
        category_name,
        product_name,
        total_revenue,
        RANK() OVER (
            PARTITION BY category_name
            ORDER BY total_revenue DESC
        ) AS product_rank
    FROM product_revenue
)
SELECT
    category_name,
    product_name,
    ROUND(total_revenue::NUMERIC, 2) AS total_revenue,
    product_rank
FROM ranked_products
WHERE product_rank <= 5
ORDER BY category_name, product_rank;
-- Interpretation:
-- The Smart Watch recorded the highest product revenue overall
-- at NGN 4,922,750, followed by the Blender at NGN 4,116,000.
-- The ranking identifies the top five revenue-generating products
-- separately within each of the eight product categories.



-- BUSINESS QUESTION 3:
-- What is each customer's lifetime value, and which tier
-- (Bronze, Silver, or Gold) do they belong to?

SELECT
    customer_id,
    first_name,
    last_name,
    ROUND(lifetime_value::NUMERIC, 2) AS lifetime_value,
    CASE
        WHEN lifetime_value >= 150000 THEN 'Gold'
        WHEN lifetime_value >= 50000 THEN 'Silver'
        ELSE 'Bronze'
    END AS customer_tier
FROM analytics.customer_lifetime_value
ORDER BY lifetime_value DESC;
-- Interpretation:
-- Of the 310 customers, 181 are classified as Gold,
-- 106 as Silver, and 23 as Bronze. Gold customers form
-- the largest segment. Six customers have a lifetime
-- value of zero based on the recorded successful payments.




-- BUSINESS QUESTION 4:
-- What is the payment success rate for each payment method?

SELECT
    payment_method,
    COUNT(*) AS total_payment_attempts,
    COUNT(*) FILTER (
        WHERE LOWER(payment_status) = 'successful'
    ) AS successful_payments,
    COUNT(*) FILTER (
        WHERE LOWER(payment_status) = 'failed'
    ) AS failed_payments,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE LOWER(payment_status) = 'successful'
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS success_rate_percentage
FROM analytics.fact_payments
GROUP BY payment_method
ORDER BY success_rate_percentage DESC;
-- Interpretation:
-- Pay on delivery recorded the highest payment success rate
-- at 79.55%, followed by bank transfer at 79.37%.
-- Card payments recorded the lowest success rate at 75.26%.




-- BUSINESS QUESTION 5:
-- How many customers are new versus returning customers each month?

WITH customer_first_order AS (
    SELECT
        customer_key,
        MIN(order_date_key) AS first_order_date_key
    FROM analytics.fact_orders
    WHERE LOWER(status) NOT IN ('cancelled', 'refunded')
    GROUP BY customer_key
),
monthly_customer_activity AS (
    SELECT DISTINCT
        fo.customer_key,
        d.year,
        d.month,
        d.month_name,
        cfo.first_order_date_key
    FROM analytics.fact_orders AS fo
    INNER JOIN analytics.dim_date AS d
        ON fo.order_date_key = d.date_key
    INNER JOIN customer_first_order AS cfo
        ON fo.customer_key = cfo.customer_key
    WHERE LOWER(fo.status) NOT IN ('cancelled', 'refunded')
)
SELECT
    year,
    month,
    month_name,
    COUNT(*) FILTER (
        WHERE first_order_date_key IN (
            SELECT date_key
            FROM analytics.dim_date
            WHERE year = mca.year
              AND month = mca.month
        )
    ) AS new_customers,
    COUNT(*) FILTER (
        WHERE first_order_date_key NOT IN (
            SELECT date_key
            FROM analytics.dim_date
            WHERE year = mca.year
              AND month = mca.month
        )
    ) AS returning_customers,
    COUNT(*) AS total_active_customers
FROM monthly_customer_activity AS mca
GROUP BY year, month, month_name
ORDER BY year, month;
-- Interpretation:
-- Returning-customer activity generally increased throughout
-- the year, reaching 98 customers in October. August and
-- October recorded the highest monthly active-customer counts
-- at 116 each. December recorded five returning customers
-- and no new customers in the available data.