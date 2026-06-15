-- ============================================================
-- USER PURCHASE-COUNT FREQUENCY (descriptive appendix)
--
-- One row per (user_id, experiment_group); count purchase events per user,
-- bin as 0/1/2/3/4/5+ (the value 5 represents the open "5+" bucket), then
-- count users per bin within each arm. Users with zero purchases are kept
-- (they land in the 0 bin).
--
-- Descriptive distributional view only. NOT a model; no causal claim about
-- purchase ordering.
--
-- Loading mirrors main_analysis/ab_analysis.sql: read the raw CSV directly with
-- DuckDB. The Python runner registers it as the table `customers`.
-- ============================================================

CREATE OR REPLACE TABLE purchase_count_frequency AS
WITH count_event AS (
    -- Per-user event counts.
    -- IMPORTANT: SUM(CASE ... ELSE 0 END), not COUNT(...). COUNT would also
    -- count the 0s (they are non-NULL) and return the user's TOTAL event count
    -- in every column instead of the per-type count.
    SELECT
        user_id,
        experiment_group,
        SUM(CASE WHEN event_type = 'impression'  THEN 1 ELSE 0 END) AS impression,
        SUM(CASE WHEN event_type = 'click'       THEN 1 ELSE 0 END) AS click,
        SUM(CASE WHEN event_type = 'add_to_cart' THEN 1 ELSE 0 END) AS add_to_cart,
        SUM(CASE WHEN event_type = 'purchase'    THEN 1 ELSE 0 END) AS purchase
    FROM customers
    WHERE experiment_group IN ('control', 'variant')
    GROUP BY user_id, experiment_group
),

purchase AS (
    -- Cap the purchase count at 5 (so 5 represents the open "5+" bucket).
    SELECT
        user_id,
        impression + click + add_to_cart AS not_purchase,
        CASE WHEN purchase >= 5 THEN 5 ELSE purchase END AS purchase,
        experiment_group
    FROM count_event
)

-- Frequency table: users per (arm, capped purchase count).
-- Reads FROM purchase (the capped table) so the 5+ cap actually applies.
SELECT
    experiment_group,
    purchase,
    COUNT(user_id) AS freq
FROM purchase
GROUP BY purchase, experiment_group
ORDER BY experiment_group, purchase;
