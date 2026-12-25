# Answer table

## Q1: Delivered orders after cleaning (16 weeks)
|delivered_orders|
|---|
|316981|

```sql
SELECT count(*) AS delivered_orders FROM orders;
```

## Q2: Net GMV by city since launch, ranked
|rnk|city|net_gmv|
|---|---|---|
|1|Bengaluru|32123771.74|
|2|Mumbai|29164027.49|
|3|Gurugram|17017372.66|
|4|Hyderabad|16815852.52|

```sql
SELECT rank() OVER (ORDER BY sum(gmv-refund) DESC) AS rnk, city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY 1;
```

## Q3: Night share of orders since launch (%)
|night_share_pct|
|---|
|16.89|

```sql
SELECT round(100.0*avg(is_night::INT),2) AS night_share_pct FROM orders WHERE since_launch;
```

## Q4: AOV, night vs day, since launch
|period|aov|
|---|---|
|night|475.08|
|day|575.3|

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q5: On-time %, night vs day, since launch
|period|on_time_pct|
|---|---|
|night|80.31|
|day|66.58|

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(100.0*avg(on_time::INT),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q6: Contribution margin per order, night vs day, since launch
|period|cm_per_order|
|---|---|
|night|-21.52|
|day|97.17|

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
  round((sum(net_revenue-rider_cost-packaging) - CASE WHEN is_night THEN (SELECT sum(store_cost) FROM store_nights) ELSE 0 END)/count(*),2) AS cm_per_order
FROM orders WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;
```

## Q7: Night contribution margin per order by city, most negative first
|city|cm_per_night_order|
|---|---|
|Hyderabad|-52.14|
|Gurugram|-50.65|
|Mumbai|-9.41|
|Bengaluru|-1.77|

```sql
WITH o AS (SELECT city, count(*) n, sum(net_revenue-rider_cost-packaging) c FROM orders WHERE since_launch AND is_night GROUP BY 1),
s AS (SELECT city, sum(store_cost) sc FROM store_nights GROUP BY 1)
SELECT city, round((c-sc)/n,2) AS cm_per_night_order FROM o JOIN s USING(city) ORDER BY 2;
```

## Q8: Night repeat rate (%)
|night_customers|repeaters|repeat_pct|
|---|---|---|
|8968|7687|85.72|

```sql
WITH u AS (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND is_night GROUP BY 1)
SELECT count(*) AS night_customers, count(*) FILTER (WHERE n>=2) AS repeaters, round(100.0*count(*) FILTER (WHERE n>=2)/count(*),2) AS repeat_pct FROM u;
```

## Q9: Refund rate (% of GMV), night vs day, since launch
|period|refund_rate_pct|
|---|---|
|night|2.719|
|day|1.81|

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(100*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q10: Duplicate rows removed
|duplicates_removed|
|---|
|3702|

```sql
SELECT (SELECT count(*) FROM std) - (SELECT count(*) FROM dedup) AS duplicates_removed;
```

## Q11: Raw rows stamped in UTC
|utc_rows|
|---|
|102224|

```sql
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
```

## Q12: Night orders per assigned user since launch, by group
|grp|night_orders|users|per_user|lift_pct|
|---|---|---|---|---|
|control|13589|20902|0.6501|0.0|
|free_delivery|15754|21098|0.7467|14.85|

```sql
WITH n AS (SELECT grp, count(*) n FROM orders WHERE since_launch AND is_night GROUP BY 1),
a AS (SELECT experiment_group grp, count(*) users FROM assign GROUP BY 1),
x AS (SELECT grp, n, users, n*1.0/users AS per_user FROM n JOIN a USING(grp))
SELECT grp, n AS night_orders, users, round(per_user,4) AS per_user,
  round(100*(per_user/(SELECT per_user FROM x WHERE grp='control')-1),2) AS lift_pct FROM x ORDER BY grp;
```
