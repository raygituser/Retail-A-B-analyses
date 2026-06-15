-- ============================================================
-- Initial exploratory data analysis 
-- ============================================================


--Same cleaning as from main analyses script ab_analyses.sql

CREATE OR REPLACE TABLE ev AS
SELECT
    CAST(user_id AS VARCHAR) AS user_id,
    CAST(product_id AS VARCHAR) AS product_id,
    LOWER(TRIM(experiment_group)) AS experiment_group,
    event_type,
    strptime(event_time, '%m/%d/%Y %H:%M') AS event_time,
    CAST(price AS DOUBLE) AS price
FROM read_csv_auto('{csv_path}')
WHERE user_id IS NOT NULL AND product_id IS NOT NULL
  AND LOWER(TRIM(experiment_group)) IN ('control', 'variant');

-- 1. Event-type frequency by group_experience.
CREATE OR REPLACE TABLE event_type_frequency AS
SELECT experiment_group, event_type, COUNT(*) AS events,
       COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (PARTITION BY experiment_group) AS share_within_arm
FROM ev
GROUP BY experiment_group, event_type
ORDER BY experiment_group, event_type;

-- 2. Revenue by day (day = a time index to watch the flow), per arm.
CREATE OR REPLACE TABLE revenue_by_day AS
SELECT experiment_group,
       date_trunc('day', event_time)::DATE AS day,
       SUM(CASE WHEN event_type = 'purchase' THEN price ELSE 0 END) AS revenue,
       COUNT(*) FILTER (WHERE event_type = 'purchase') AS purchases
FROM ev
GROUP BY experiment_group, day
ORDER BY experiment_group, day;

-- 3. Day-to-day product overlap, per group. For each day, how many DISTINCT products it shares
--    with every other day (list intersection). High avg overlap = the catalogue recurs across
--    days; low = that day showed comparatively unique products. (Adapted from the analyst's
--    Snowflake sketch: array_agg(DISTINCT) + list_intersect + len.)
CREATE OR REPLACE TABLE day_product_overlap AS
WITH unique_prod AS (
    SELECT DISTINCT experiment_group, product_id, date_trunc('day', event_time)::DATE AS day
    FROM ev
),
day_prod AS (
    SELECT experiment_group, day, array_agg(DISTINCT product_id) AS prods
    FROM unique_prod GROUP BY experiment_group, day
),
pairs AS (
    SELECT a.experiment_group, a.day AS current_day,
           len(list_intersect(a.prods, b.prods)) AS n_overlap,
           len(a.prods) AS n_products_that_day
    FROM day_prod a
    JOIN day_prod b ON a.experiment_group = b.experiment_group AND a.day <> b.day
)
SELECT experiment_group, current_day AS day,
       ANY_VALUE(n_products_that_day) AS products_that_day,
       AVG(n_overlap) AS avg_overlap_with_other_days,
       MIN(n_overlap) AS min_overlap,
       MAX(n_overlap) AS max_overlap
FROM pairs
GROUP BY experiment_group, current_day
ORDER BY experiment_group, current_day;
