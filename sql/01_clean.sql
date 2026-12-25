-- Cleaning pipeline (DuckDB). Run from repo root via run.py
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv_auto('data/orders.csv', types={'created_at':'VARCHAR'});
CREATE OR REPLACE TABLE stores AS SELECT * FROM 'data/stores.csv';
CREATE OR REPLACE TABLE assign AS SELECT * FROM 'data/experiment_assignment.csv';
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM 'data/cost_rider_by_hour.csv';

-- 1. city spellings, 2. UTC ('...Z', legacy_pos) -> IST (+5:30)
CREATE OR REPLACE TABLE std AS
SELECT * EXCLUDE (city, created_at),
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city,
  CASE WHEN created_at LIKE '%Z' THEN strptime(created_at,'%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
       ELSE strptime(created_at,'%Y-%m-%d %H:%M:%S') END AS ts
FROM raw;

-- 3. duplicates: same order logged by app and legacy_pos (identical once normalised)
CREATE OR REPLACE TABLE dedup AS SELECT DISTINCT * EXCLUDE (source_system) FROM std;
-- 4. test orders
CREATE OR REPLACE TABLE clean AS SELECT * FROM dedup WHERE NOT is_test;

-- 5. refunds: negative '-R' rows are netted onto the parent order and take the PARENT's timestamp
CREATE OR REPLACE TABLE refunds AS
SELECT replace(order_id,'-R','') AS order_id, -sum(gmv) AS refund FROM clean WHERE status='REFUNDED' GROUP BY 1;

CREATE OR REPLACE TABLE orders AS
SELECT c.order_id, c.customer_id, c.store_id, c.rider_id, c.city, c.ts,
  hour(c.ts) AS hr, hour(c.ts) < 4 AS is_night, c.ts >= TIMESTAMP '2026-09-28' AS since_launch,
  date_trunc('week', c.ts)::DATE AS week, a.experiment_group AS grp,
  c.gmv, c.discount, c.delivery_fee, coalesce(r.refund,0) AS refund,
  c.delivered_minutes <= c.promised_minutes AS on_time,
  (0.22*(c.gmv-c.discount)+c.delivery_fee)::DOUBLE AS net_revenue,
  rc.rider_cost_per_order AS rider_cost, 7.0::DOUBLE AS packaging
FROM clean c
LEFT JOIN refunds r USING (order_id)
LEFT JOIN assign a USING (customer_id)
JOIN rider_cost rc ON rc.hour = hour(c.ts)
WHERE c.status='DELIVERED';

-- 6. night store cost: every night-enabled store x every night since launch, orders or not
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, d::DATE AS night, date_trunc('week', d)::DATE AS week, 2300.0::DOUBLE AS store_cost,
  (SELECT count(*) FROM orders o WHERE o.store_id=s.store_id AND o.is_night AND o.ts::DATE=d::DATE) AS n_orders
FROM stores s, generate_series(TIMESTAMP '2026-09-28', (SELECT max(ts)::DATE FROM orders)::TIMESTAMP, INTERVAL 1 DAY) t(d)
WHERE s.night_enabled;
