-- Zippto Night Owl (DuckDB). Run from the folder that holds the dataset CSVs.

-- CLEANING
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('orders.csv', header=true, types={'created_at':'VARCHAR'});
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv('stores.csv', header=true);
CREATE OR REPLACE TABLE rider AS SELECT * FROM read_csv('cost_rider_by_hour.csv', header=true);
CREATE OR REPLACE TABLE exp AS SELECT * FROM read_csv('experiment_assignment.csv', header=true);

-- IST conversion (rows ending in Z are UTC, +5:30) and city spellings
CREATE OR REPLACE TABLE std AS
SELECT * EXCLUDE (city, created_at),
  CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP)
    + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts,
  CASE lower(trim(city))
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
    WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city
FROM raw;

-- one row per order_id + status (cross-system copies match after IST conversion)
CREATE OR REPLACE TABLE dedup AS SELECT DISTINCT ON (order_id, status) * FROM std;

CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id,'-R$','') AS order_id, -sum(gmv) AS refund
FROM dedup WHERE status='REFUNDED' AND NOT is_test GROUP BY 1;

CREATE OR REPLACE TABLE orders AS
SELECT d.*, coalesce(r.refund,0) AS refund,
  CASE WHEN hour(d.ts)<4 THEN 'night' ELSE 'day' END AS period,
  d.ts >= TIMESTAMP '2026-09-28' AS since_launch
FROM dedup d LEFT JOIN refunds r USING (order_id)
WHERE d.status='DELIVERED' AND NOT d.is_test;

-- margin per order before night store cost
CREATE OR REPLACE VIEW econ AS
SELECT o.*, 0.22*(gmv-discount) + delivery_fee - rider_cost_per_order - 7 AS cm_pre_store
FROM orders o JOIN rider ON rider.hour = hour(o.ts);

-- night store cost: every night-enabled store, every night since launch
CREATE OR REPLACE VIEW store_cost AS
SELECT city, count(*) * 2300 *
  (SELECT date_diff('day', DATE '2026-09-28', max(ts)::DATE)+1 FROM orders) AS cost
FROM stores WHERE night_enabled GROUP BY city;

-- Q1
SELECT count(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT round(100.0*avg((period='night')::INT),2) AS night_share_pct FROM orders WHERE since_launch;
-- Q4, Q5, Q9
SELECT period, count(*) AS orders, round(avg(gmv),2) AS aov,
  round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct,
  round(100*sum(refund)/sum(gmv),2) AS refund_rate_pct
FROM orders WHERE since_launch GROUP BY period;
-- Q6
SELECT period,
  round((sum(cm_pre_store) - CASE WHEN period='night' THEN (SELECT sum(cost) FROM store_cost) ELSE 0 END)/count(*),2) AS cm_per_order,
  round((sum(cm_pre_store - refund) - CASE WHEN period='night' THEN (SELECT sum(cost) FROM store_cost) ELSE 0 END)/count(*),2) AS cm_if_refunds_deducted
FROM econ WHERE since_launch GROUP BY period;
-- Q7
SELECT e.city, round((sum(cm_pre_store)-any_value(s.cost))/count(*),2) AS night_cm_per_order
FROM econ e JOIN store_cost s USING (city)
WHERE since_launch AND period='night' GROUP BY e.city ORDER BY 2;
-- Q8
SELECT count(*) AS night_customers, round(100.0*avg((n>=2)::INT),2) AS repeat_pct FROM
 (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND period='night' GROUP BY 1);
-- Q10
SELECT (SELECT count(*) FROM raw) - (SELECT count(*) FROM dedup) AS duplicate_rows_removed;
-- Q11
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH per_user AS (
 SELECT x.customer_id, x.experiment_group AS grp, count(o.order_id) AS n
 FROM exp x LEFT JOIN orders o ON o.customer_id=x.customer_id AND o.since_launch AND o.period='night'
 GROUP BY 1,2),
g AS (SELECT grp, count(*) users, sum(n) night_orders, avg(n) per_user, var_samp(n) v FROM per_user GROUP BY grp)
SELECT f.users AS free_users, c.users AS control_users, f.night_orders AS free_orders, c.night_orders AS control_orders,
 round(f.per_user,4) AS free_per_user, round(c.per_user,4) AS control_per_user,
 round(100*(f.per_user/c.per_user-1),2) AS lift_pct,
 round(f.per_user-c.per_user - 1.96*sqrt(f.v/f.users+c.v/c.users),4) AS diff_ci_low,
 round(f.per_user-c.per_user + 1.96*sqrt(f.v/f.users+c.v/c.users),4) AS diff_ci_high
FROM g f, g c WHERE f.grp='free_delivery' AND c.grp='control';
