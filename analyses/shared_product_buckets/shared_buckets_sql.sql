-- ============================================================
-- This script mostly is derived from the main analyses query with a caviat. Ths script divides each 
-- experiment_group into further groups first based on popularity defined by the count of users that got 
-- impressioned by the product. We have the following to splits  
--   ProductBucket = popularity tercile (niche / medium / popular)  = CONTROL exposure
--   PriceBucket   = price tercile     (cheap / mid / expensive)    = CONTROL median price 
-- ============================================================
CREATE OR REPLACE TABLE raw_events AS
SELECT * FROM read_csv_auto('{csv_path}');

CREATE OR REPLACE TABLE cleaned_events AS
SELECT
    CAST(user_id AS VARCHAR)    AS user_id,
    CAST(product_id AS VARCHAR) AS product_id,
    LOWER(TRIM(experiment_group)) AS experiment_group,
    CASE WHEN LOWER(TRIM(event_type)) = 'add_to_card' THEN 'add_to_cart'
         ELSE LOWER(TRIM(event_type)) END AS event_type,
    CAST(price AS DOUBLE) AS price
FROM raw_events
WHERE user_id IS NOT NULL AND product_id IS NOT NULL
  AND LOWER(TRIM(experiment_group)) IN ('control', 'variant')
  AND LOWER(TRIM(event_type)) IN ('impression', 'click', 'add_to_cart', 'add_to_card', 'purchase');

-- Validity guard: a user must belong to exactly one experiment group.
CREATE OR REPLACE TABLE valid_events AS
SELECT e.*
FROM cleaned_events e
JOIN (SELECT user_id FROM cleaned_events GROUP BY user_id
      HAVING COUNT(DISTINCT experiment_group) = 1) ok USING (user_id);

-- One row per (user, product, group): nested reach flags + purchase economics.
-- Column names keep impression/click/cart/purchase but now mean "reached this stage".
CREATE OR REPLACE TABLE user_product AS
WITH deepest AS (
    SELECT
        user_id, product_id, experiment_group,
        MAX(CASE event_type WHEN 'impression' THEN 1 WHEN 'click' THEN 2
                 WHEN 'add_to_cart' THEN 3 WHEN 'purchase' THEN 4 END)  AS deepest_stage,
        COUNT(*) FILTER (WHERE event_type = 'purchase')                 AS purchase_count,
        SUM(CASE WHEN event_type = 'purchase' THEN price ELSE 0 END)    AS purchase_revenue
    FROM valid_events
    GROUP BY user_id, product_id, experiment_group
)
SELECT
    user_id, product_id, experiment_group,
    1                          AS impression,  
    (deepest_stage >= 2)::INT  AS click,        
    (deepest_stage >= 3)::INT  AS cart,        
    (deepest_stage >= 4)::INT  AS purchase,    
    purchase_count, purchase_revenue
FROM deepest;

-- Per-product, treatment-independent attributes for bucketing.
--   popularity = frequency of unique users per product in control group
CREATE OR REPLACE TABLE product_popularity AS
SELECT
    product_id,
    COUNT(DISTINCT CASE WHEN experiment_group = 'control' THEN user_id END)        AS control_impressions,
    COUNT(DISTINCT user_id || '|' || experiment_group)                             AS total_impressions,
    median(price) FILTER (WHERE event_type = 'purchase' AND experiment_group = 'control') AS control_median_purchase_price,
    median(price) FILTER (WHERE event_type = 'purchase')                           AS median_purchase_price
FROM valid_events
GROUP BY product_id;
