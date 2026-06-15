CREATE OR REPLACE TABLE user_product AS
WITH deepest AS (
    SELECT
        user_id, product_id, lower(trim(experiment_group)) AS experiment_group,
        MAX(CASE lower(trim(event_type)) WHEN 'impression' THEN 1 WHEN 'click' THEN 2
                 WHEN 'add_to_cart' THEN 3 WHEN 'purchase' THEN 4 END) AS deepest_stage,
        SUM(CASE WHEN lower(trim(event_type)) = 'purchase' THEN price ELSE 0 END) AS revenue
    FROM read_csv_auto(getvariable('csv_path'))
    WHERE lower(trim(experiment_group)) IN ('control', 'variant')
    GROUP BY user_id, product_id, experiment_group
)
SELECT
    user_id, product_id, experiment_group,
    1 AS impression,
    (deepest_stage >= 2)::INT AS click,
    (deepest_stage >= 3)::INT AS cart,
    (deepest_stage >= 4)::INT AS purchase,
    revenue
FROM deepest;

CREATE OR REPLACE TABLE funnel_conditional_probs AS
SELECT
    experiment_group,
    AVG(click) AS click_given_impression,
    SUM(CASE WHEN click = 1 THEN cart ELSE 0 END) * 1.0 / NULLIF(SUM(click), 0) AS cart_given_click,
    SUM(CASE WHEN cart = 1 THEN purchase ELSE 0 END) * 1.0 / NULLIF(SUM(cart), 0) AS purchase_given_cart,
    AVG(purchase) AS purchase_given_impression
FROM user_product
GROUP BY experiment_group;

CREATE OR REPLACE TABLE user_revenue AS
SELECT user_id, experiment_group, SUM(revenue) AS revenue
FROM user_product
GROUP BY user_id, experiment_group
HAVING SUM(revenue) > 0;
