-- ============================================================
-- SCRIPT FOR MAIN ANALYSES

--Starting from cleaning data and making shure the user group is mutually exclusive before moving on to 
-- implemeting correct interpretation of event_type logic where we need to make sure that we define what info lies in the event_type='click'
--or event_type='purchase'. For eksample 'click' is second in the funnel so when we use  row with this label we also need to make shure is it 
--counted for in statistics realted to impression since for the user to click the user must have got an impression first. 
--We continue processing the data making summaries bought on on user and grpoup level bogth for the control and variant group. 
--The gooal with this script is to define our KPI's ranging from purchase_convertion_rate as our main secondary kpis bing click_rate, 
--add_to_cart_rate, purchase_rate. We also calculate global and buyer level revenue in additional to statistics on price and product. 
-- ============================================================

-- 0. Raw events. In a warehouse, replace this with the source event table.
CREATE OR REPLACE TABLE ev AS
SELECT *
FROM read_csv_auto('../data_analyst_personalisation_events_v2.csv');

-- 1. Make sure coltypes matches with expectation and restrict set to all none NULL values
CREATE OR REPLACE TABLE cleaned_events AS
SELECT
    CAST(user_id AS VARCHAR) AS user_id,
    CAST(product_id AS VARCHAR) AS product_id,
    LOWER(TRIM(experiment_group)) AS experiment_group,
    event_type,

    strptime(event_time, '%m/%d/%Y %H:%M') AS event_ts,
    CAST(price AS DOUBLE) AS price
FROM ev
WHERE user_id IS NOT NULL
  AND product_id IS NOT NULL
  AND LOWER(TRIM(experiment_group)) IN ('control', 'variant')
  AND LOWER(TRIM(event_type)) IN (
      'impression', 'click', 'add_to_cart', 'add_to_card', 'purchase'
  );

-- 2. Make sure users do not co-occurre in bougth control and variant group
CREATE OR REPLACE TABLE valid_events AS
SELECT e.*
FROM cleaned_events e
JOIN (
    SELECT user_id
    FROM cleaned_events
    GROUP BY user_id
    HAVING COUNT(DISTINCT experiment_group) = 1
) valid_users USING (user_id);

-- 3. Gathering some relevant statistics. deep_stage column is created because event_type returns last state in funnel pr row.
-- To get correct count of each event_type cathegory 
--we need to make shure that when we are counting a click when we are looking at rows which has deeper funnel state. 
--if row is add_to_cart then we know that the user has been in impression and click state before reaching add_to_cart. 
CREATE OR REPLACE TABLE user_product AS
WITH deepest AS (
    SELECT
        user_id,
        product_id,
        experiment_group,
        MAX(CASE event_type
                WHEN 'impression'  THEN 1
                WHEN 'click'        THEN 2
                WHEN 'add_to_cart'  THEN 3
                WHEN 'purchase'     THEN 4 END) AS deepest_stage,
        SUM(CASE WHEN event_type = 'purchase' THEN price ELSE 0 END) AS revenue,
        COUNT(*) FILTER (WHERE event_type = 'purchase') AS purchases
    FROM valid_events
    GROUP BY user_id, product_id, experiment_group
)
SELECT
    user_id,
    product_id,
    experiment_group,
    deepest_stage,
    1                              AS reached_impression,  -- every pair was shown
    (deepest_stage >= 2)::INT      AS reached_click,
    (deepest_stage >= 3)::INT      AS reached_cart,
    (deepest_stage >= 4)::INT      AS reached_purchase,
    purchases,
    revenue
FROM deepest;

-- 4. Defineing User-level event statistics pr experiment_group.

CREATE OR REPLACE TABLE user_level AS
SELECT
    user_id,
    experiment_group,
    MIN(event_ts) AS first_event_ts,
    MIN(CASE WHEN event_type = 'impression' THEN event_ts END) AS first_exposure_ts,
    MAX((event_type IN ('impression', 'click', 'add_to_cart', 'purchase'))::INT) AS had_impression,
    MAX((event_type IN ('click', 'add_to_cart', 'purchase'))::INT) AS had_click,
    MAX((event_type IN ('add_to_cart', 'purchase'))::INT) AS had_cart,
    MAX((event_type = 'purchase')::INT) AS had_purchase,
    COUNT(*) FILTER (WHERE event_type = 'impression') AS impressions,
    COUNT(*) FILTER (WHERE event_type = 'click') AS clicks,
    COUNT(*) FILTER (WHERE event_type = 'add_to_cart') AS carts,
    COUNT(*) FILTER (WHERE event_type = 'purchase') AS purchases,
    SUM(CASE WHEN event_type = 'purchase' THEN price ELSE 0 END) AS revenue,
    COUNT(DISTINCT product_id) AS products_touched,
    COUNT(DISTINCT product_id) FILTER (WHERE event_type = 'purchase') AS products_purchased,
    AVG(price) FILTER (WHERE event_type = 'impression') AS avg_impression_price_user,
    AVG(price) FILTER (WHERE event_type = 'purchase') AS avg_purchase_price_user
FROM valid_events
GROUP BY user_id, experiment_group;

-- 5. Experiment summary.
--    Rates are among exposed users. 
CREATE OR REPLACE TABLE experiment_summary AS
SELECT
    experiment_group,
    COUNT(*) AS observed_users,
    SUM(had_impression) AS exposed_users,
    SUM(CASE WHEN had_impression = 1 THEN had_click ELSE 0 END) AS click_users,
    SUM(CASE WHEN had_impression = 1 THEN had_cart ELSE 0 END) AS cart_users,
    SUM(CASE WHEN had_impression = 1 THEN had_purchase ELSE 0 END) AS buyers,
    SUM(purchases) AS purchases,
    SUM(revenue) AS revenue,
    SUM(CASE WHEN had_impression = 1 THEN had_click ELSE 0 END) * 1.0
        / NULLIF(SUM(had_impression), 0) AS click_user_rate,
    SUM(CASE WHEN had_impression = 1 THEN had_cart ELSE 0 END) * 1.0
        / NULLIF(SUM(had_impression), 0) AS add_to_cart_user_rate,
    SUM(CASE WHEN had_impression = 1 THEN had_purchase ELSE 0 END) * 1.0
        / NULLIF(SUM(had_impression), 0) AS purchase_conversion,
    -- revenue per BUYER (revenue conditional on purchasing). We do NOT report revenue per
    -- exposed user (ARPU): in this data revenue exists only for buyers, so the buyer-level
    -- figure is the meaningful spend metric. Conversion (above) already carries the "how
    -- many buy" half of the story.
    SUM(revenue) * 1.0
        / NULLIF(SUM(CASE WHEN had_impression = 1 THEN had_purchase ELSE 0 END), 0) AS revenue_per_buyer,
    SUM(revenue) * 1.0 / NULLIF(SUM(purchases), 0) AS avg_purchase_price,
    AVG(products_touched) AS avg_products_touched_per_user
FROM user_level
GROUP BY experiment_group
ORDER BY experiment_group;



-- 6. 
--   calculating revenue and purchase stats bougth on global and buyer level 
CREATE OR REPLACE TABLE revenue_decomposition AS
SELECT
    experiment_group,
    SUM(had_impression) AS exposed_users,
    SUM(CASE WHEN had_impression = 1 THEN had_purchase ELSE 0 END) AS buyers,
    SUM(CASE WHEN had_impression = 1 THEN had_purchase ELSE 0 END) * 1.0
        / NULLIF(SUM(had_impression), 0) AS purchase_conversion,
    SUM(purchases) AS purchases,
    SUM(purchases) * 1.0
        / NULLIF(SUM(CASE WHEN had_impression = 1 THEN had_purchase ELSE 0 END), 0)
        AS purchases_per_buyer,
    SUM(revenue) * 1.0 / NULLIF(SUM(purchases), 0) AS avg_purchase_price,
    SUM(revenue) * 1.0
        / NULLIF(SUM(CASE WHEN had_impression = 1 THEN had_purchase ELSE 0 END), 0) AS revenue_per_buyer
FROM user_level
GROUP BY experiment_group
ORDER BY experiment_group;

-- 7.computing the empirical conditional frequency for subsequent state in funnel 
CREATE OR REPLACE TABLE ordered_funnel_summary AS
SELECT
    experiment_group,
    COUNT(*) AS impression_pairs,                       -- every pair was shown
    SUM(reached_click) AS click_pairs,
    SUM(reached_cart) AS cart_pairs,
    SUM(reached_purchase) AS purchase_pairs,
    -- conditional step rates (the click-tree): each stage given the previous one
    SUM(reached_click) * 1.0 / NULLIF(COUNT(*), 0)              AS click_given_impression,
    SUM(reached_cart) * 1.0 / NULLIF(SUM(reached_click), 0)     AS cart_given_click,
    SUM(reached_purchase) * 1.0 / NULLIF(SUM(reached_cart), 0)  AS purchase_given_cart,
    -- full funnel = share of shown pairs that end in purchase
    SUM(reached_purchase) * 1.0 / NULLIF(COUNT(*), 0)          AS purchase_given_impression
FROM user_product
GROUP BY experiment_group
ORDER BY experiment_group;

-- 8. Price stats.
CREATE OR REPLACE TABLE price_mix_summary AS
SELECT
    experiment_group,
    AVG(price) FILTER (WHERE event_type = 'impression') AS avg_impression_price,
    AVG(price) FILTER (WHERE event_type = 'purchase') AS avg_purchase_price,
    quantile_cont(price, 0.25) FILTER (WHERE event_type = 'purchase') AS p25_purchase_price,
    quantile_cont(price, 0.50) FILTER (WHERE event_type = 'purchase') AS median_purchase_price,
    quantile_cont(price, 0.75) FILTER (WHERE event_type = 'purchase') AS p75_purchase_price,
    quantile_cont(price, 0.90) FILTER (WHERE event_type = 'purchase') AS p90_purchase_price,
    COUNT(*) FILTER (WHERE event_type = 'purchase') AS purchase_events
FROM valid_events
GROUP BY experiment_group
ORDER BY experiment_group;

-- 9. Product summary on top 10 .
CREATE OR REPLACE TABLE product_mix_summary AS
WITH product_purchases AS (
    SELECT
        experiment_group,
        product_id,
        COUNT(*) AS purchase_count
    FROM valid_events
    WHERE event_type = 'purchase'
    GROUP BY experiment_group, product_id
),

-- rank product pr count
ranked_purchases AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY experiment_group
            ORDER BY purchase_count DESC, product_id
        ) AS purchase_rank
    FROM product_purchases
),
--extract top 10 product pr experimentgroup
top10 AS (
    SELECT
        experiment_group,
        SUM(CASE WHEN purchase_rank <= 10 THEN purchase_count ELSE 0 END) AS top_10_purchases,
        SUM(purchase_count) AS total_purchases
    FROM ranked_purchases
    GROUP BY experiment_group
),

-- average purchase pr buyer
user_products AS (
    SELECT
        experiment_group,
        AVG(products_touched) AS avg_products_touched_per_user,
        AVG(CASE WHEN had_purchase = 1 THEN products_purchased END) AS avg_products_purchased_per_buyer
    FROM user_level
    GROUP BY experiment_group
)


SELECT
    t.experiment_group,
    t.top_10_purchases * 1.0 / NULLIF(t.total_purchases, 0) AS top_10_product_share_of_purchases,
    COUNT(DISTINCT p.product_id) AS unique_products_purchased,
    u.avg_products_touched_per_user,
    u.avg_products_purchased_per_buyer
FROM top10 t
JOIN product_purchases p USING (experiment_group)
JOIN user_products u USING (experiment_group)
GROUP BY
    t.experiment_group,
    t.top_10_purchases,
    t.total_purchases,
    u.avg_products_touched_per_user,
    u.avg_products_purchased_per_buyer
ORDER BY t.experiment_group;

-- 10. Product concentration control versus variant.
CREATE OR REPLACE TABLE product_concentration_summary AS
WITH product_purchases AS (
    SELECT
        experiment_group,
        product_id,
        COUNT(*) AS purchase_count
    FROM valid_events
    WHERE event_type = 'purchase'
    GROUP BY experiment_group, product_id
),
shares AS (
    SELECT
        experiment_group,
        product_id,
        purchase_count,
        purchase_count * 1.0
            / SUM(purchase_count) OVER (PARTITION BY experiment_group)
            AS product_purchase_share
    FROM product_purchases
)
SELECT
    experiment_group,
    SUM(purchase_count) AS purchase_events,
    SUM(product_purchase_share * product_purchase_share) AS hhi_product_concentration,
    1.0 / NULLIF(SUM(product_purchase_share * product_purchase_share), 0)
        AS effective_product_count
FROM shares
GROUP BY experiment_group
ORDER BY experiment_group;

-- 11. Event mix summary for initial data inspection.
CREATE OR REPLACE TABLE event_type_summary AS
SELECT
    experiment_group,
    event_type,
    COUNT(*) AS event_count,
    COUNT(DISTINCT user_id) AS users_with_event,
    COUNT(DISTINCT product_id) AS products_with_event,
    AVG(price) AS avg_event_price
FROM valid_events
GROUP BY experiment_group, event_type
ORDER BY experiment_group, event_type;

-- 12. Table for Sample Ratio Mismatch check
CREATE OR REPLACE TABLE observed_balance_or_srm_input AS
SELECT
    experiment_group,
    COUNT(DISTINCT user_id) AS observed_users,
    COUNT(DISTINCT CASE WHEN event_type = 'impression' THEN user_id END)
        AS observed_exposed_users
FROM valid_events
GROUP BY experiment_group
ORDER BY experiment_group;

-- 13.  one row for varaint  and controll stats
CREATE OR REPLACE TABLE experiment_metric_lift_summary AS
WITH
control AS (
    SELECT * FROM experiment_summary WHERE experiment_group = 'control'
),
variant AS (
    SELECT * FROM experiment_summary WHERE experiment_group = 'variant'
)
SELECT
    metric,
    control_value,
    variant_value,
    variant_value - control_value AS absolute_change,
    (variant_value - control_value) / NULLIF(control_value, 0) AS relative_change
FROM (
    SELECT 'observed_users' AS metric, control.observed_users::DOUBLE AS control_value, variant.observed_users::DOUBLE AS variant_value FROM control CROSS JOIN variant
    UNION ALL SELECT 'exposed_users', control.exposed_users::DOUBLE, variant.exposed_users::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'click_users', control.click_users::DOUBLE, variant.click_users::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'cart_users', control.cart_users::DOUBLE, variant.cart_users::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'buyers', control.buyers::DOUBLE, variant.buyers::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'purchases', control.purchases::DOUBLE, variant.purchases::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'revenue', control.revenue::DOUBLE, variant.revenue::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'click_user_rate', control.click_user_rate::DOUBLE, variant.click_user_rate::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'add_to_cart_user_rate', control.add_to_cart_user_rate::DOUBLE, variant.add_to_cart_user_rate::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'purchase_conversion', control.purchase_conversion::DOUBLE, variant.purchase_conversion::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'revenue_per_buyer', control.revenue_per_buyer::DOUBLE, variant.revenue_per_buyer::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'avg_purchase_price', control.avg_purchase_price::DOUBLE, variant.avg_purchase_price::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'avg_products_touched_per_user', control.avg_products_touched_per_user::DOUBLE, variant.avg_products_touched_per_user::DOUBLE FROM control CROSS JOIN variant
);

-- 14. SQL-built revenue decomposition lift table.
CREATE OR REPLACE TABLE revenue_decomposition_lift AS
WITH
control AS (
    SELECT * FROM revenue_decomposition WHERE experiment_group = 'control'
),
variant AS (
    SELECT * FROM revenue_decomposition WHERE experiment_group = 'variant'
)
SELECT
    metric,
    control_value,
    variant_value,
    variant_value - control_value AS absolute_change,
    (variant_value - control_value) / NULLIF(control_value, 0) AS relative_change
FROM (
    SELECT 'exposed_users' AS metric, control.exposed_users::DOUBLE AS control_value, variant.exposed_users::DOUBLE AS variant_value FROM control CROSS JOIN variant
    UNION ALL SELECT 'buyers', control.buyers::DOUBLE, variant.buyers::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'purchase_conversion', control.purchase_conversion::DOUBLE, variant.purchase_conversion::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'purchases', control.purchases::DOUBLE, variant.purchases::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'purchases_per_buyer', control.purchases_per_buyer::DOUBLE, variant.purchases_per_buyer::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'avg_purchase_price', control.avg_purchase_price::DOUBLE, variant.avg_purchase_price::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'revenue_per_buyer', control.revenue_per_buyer::DOUBLE, variant.revenue_per_buyer::DOUBLE FROM control CROSS JOIN variant
);

-- 15. SQL-built product/price guardrails by group.
CREATE OR REPLACE TABLE product_mix_guardrails_by_group AS
SELECT
    price_mix_summary.experiment_group,
    price_mix_summary.avg_impression_price,
    price_mix_summary.avg_purchase_price,
    price_mix_summary.p25_purchase_price,
    price_mix_summary.median_purchase_price,
    price_mix_summary.p75_purchase_price,
    price_mix_summary.p90_purchase_price,
    price_mix_summary.purchase_events,
    product_mix_summary.top_10_product_share_of_purchases,
    product_mix_summary.unique_products_purchased,
    product_mix_summary.avg_products_touched_per_user,
    product_mix_summary.avg_products_purchased_per_buyer,
    product_concentration_summary.hhi_product_concentration,
    product_concentration_summary.effective_product_count
FROM price_mix_summary
JOIN product_mix_summary USING (experiment_group)
JOIN product_concentration_summary USING (experiment_group)
ORDER BY experiment_group;

-- 16. SQL-built product/price guardrail lift table.
CREATE OR REPLACE TABLE product_mix_guardrail_lift AS
WITH
control AS (
    SELECT * FROM product_mix_guardrails_by_group WHERE experiment_group = 'control'
),
variant AS (
    SELECT * FROM product_mix_guardrails_by_group WHERE experiment_group = 'variant'
)
SELECT
    metric,
    control_value,
    variant_value,
    variant_value - control_value AS absolute_change,
    (variant_value - control_value) / NULLIF(control_value, 0) AS relative_change
FROM (
    SELECT 'avg_impression_price' AS metric, control.avg_impression_price::DOUBLE AS control_value, variant.avg_impression_price::DOUBLE AS variant_value FROM control CROSS JOIN variant
    UNION ALL SELECT 'avg_purchase_price', control.avg_purchase_price::DOUBLE, variant.avg_purchase_price::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'p25_purchase_price', control.p25_purchase_price::DOUBLE, variant.p25_purchase_price::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'median_purchase_price', control.median_purchase_price::DOUBLE, variant.median_purchase_price::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'p75_purchase_price', control.p75_purchase_price::DOUBLE, variant.p75_purchase_price::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'p90_purchase_price', control.p90_purchase_price::DOUBLE, variant.p90_purchase_price::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'purchase_events', control.purchase_events::DOUBLE, variant.purchase_events::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'top_10_product_share_of_purchases', control.top_10_product_share_of_purchases::DOUBLE, variant.top_10_product_share_of_purchases::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'unique_products_purchased', control.unique_products_purchased::DOUBLE, variant.unique_products_purchased::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'avg_products_touched_per_user', control.avg_products_touched_per_user::DOUBLE, variant.avg_products_touched_per_user::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'avg_products_purchased_per_buyer', control.avg_products_purchased_per_buyer::DOUBLE, variant.avg_products_purchased_per_buyer::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'hhi_product_concentration', control.hhi_product_concentration::DOUBLE, variant.hhi_product_concentration::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'effective_product_count', control.effective_product_count::DOUBLE, variant.effective_product_count::DOUBLE FROM control CROSS JOIN variant
);

-- 17. SQL-built ordered funnel lift table.
CREATE OR REPLACE TABLE ordered_funnel_lift AS
WITH
control AS (
    SELECT * FROM ordered_funnel_summary WHERE experiment_group = 'control'
),
variant AS (
    SELECT * FROM ordered_funnel_summary WHERE experiment_group = 'variant'
)
SELECT
    metric,
    control_value,
    variant_value,
    variant_value - control_value AS absolute_change,
    (variant_value - control_value) / NULLIF(control_value, 0) AS relative_change
FROM (
    SELECT 'impression_pairs' AS metric, control.impression_pairs::DOUBLE AS control_value, variant.impression_pairs::DOUBLE AS variant_value FROM control CROSS JOIN variant
    UNION ALL SELECT 'click_pairs', control.click_pairs::DOUBLE, variant.click_pairs::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'cart_pairs', control.cart_pairs::DOUBLE, variant.cart_pairs::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'purchase_pairs', control.purchase_pairs::DOUBLE, variant.purchase_pairs::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'click_given_impression', control.click_given_impression::DOUBLE, variant.click_given_impression::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'cart_given_click', control.cart_given_click::DOUBLE, variant.cart_given_click::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'purchase_given_cart', control.purchase_given_cart::DOUBLE, variant.purchase_given_cart::DOUBLE FROM control CROSS JOIN variant
    UNION ALL SELECT 'purchase_given_impression', control.purchase_given_impression::DOUBLE, variant.purchase_given_impression::DOUBLE FROM control CROSS JOIN variant
);

SELECT * FROM experiment_summary;
