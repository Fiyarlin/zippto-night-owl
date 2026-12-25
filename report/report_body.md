# Zippto Night Owl: analysis report
Night = 00:00 to 04:00 IST. Since launch = from 28 Sep 2026 IST. Code: sql/, analysis.py.

## M1. Data quality
|Issue|Raw rows affected|Fix|
|---|---|---|
|UTC timestamps (legacy_pos, ending Z)|102,224|Add 5h30 to get IST|
|Non-standard city spellings or trailing space|102,359|Map to 4 cities|
|Same order logged twice (app and POS)|3,702 extra rows|Normalise, then DISTINCT without source_system|
|Test orders (is_test, C_TEST_QA, ₹1)|917 (900 after dedup)|Remove|
|Refunds as negative rows|10,128 (10,005 after dedup)|Net onto parent order, using the parent's time|
|Cancelled orders|8,793|Excluded from delivered metrics|

A plain duplicate check on raw rows finds only 1,133: the other copies differ in time zone or city spelling. Every refund row is stamped 6 hours after its order, so dating refunds by their own time would move them between night and day. Delivered minutes are blank only on refunded and cancelled rows.

|Stage|Rows|
|---|---|
|Raw|340,249|
|After removing duplicates|336,547|
|After removing test orders|335,647|
|of which delivered|316,981|
|of which refund rows|10,005|
|of which cancelled|8,661|

## M2. Unit economics (per order, since launch)
Net revenue = 22% of (GMV - discount) + delivery fee. Contribution = net revenue - rider - packaging (₹7) - night store cost. Store cost is ₹2,300 for each of 16 night stores on each of 56 nights (₹20.6 lakh), taken from a full store-night calendar; no store-night turned out to be empty.

|Hour band|Orders|GMV|Net revenue|Rider|Packaging|Store|Margin|
|---|---|---|---|---|---|---|---|
|00-04|29,343|475.08|113.71|58.00|7|70.23|-21.52|
|06-10|14,529|573.72|138.65|34.00|7|0|97.65|
|10-14|31,949|576.99|139.37|34.00|7|0|98.37|
|14-18|33,701|575.63|139.07|34.00|7|0|98.07|
|18-22|49,548|574.40|138.77|34.00|7|0|97.77|
|22-24|14,656|575.48|139.02|42.00|7|0|90.02|

|City|Night orders|Night margin per order|Day margin per order|
|---|---|---|---|
|Bengaluru|10,070|-1.77|96.98|
|Mumbai|8,973|-9.41|97.14|
|Gurugram|5,239|-50.65|97.63|
|Hyderabad|5,061|-52.14|97.14|

**Night orders are not margin-positive.** They are positive before store cost (₹48.71), negative after it.

## M4. Experiment: free night delivery (₹0) vs control (₹25)
**Randomisation.** 21,098 vs 20,902 users (sample ratio p = 0.34). Pre-launch orders (p = 0.83), pre-launch GMV (p = 0.53) and city mix (p = 0.49) are balanced. Signup tenure differs by 3 days in 256 (p = 0.009): small, and adjusting for pre-launch orders leaves the lift unchanged.

|Per assigned user (unless stated)|Control|Free|Difference (95% CI)|p|
|---|---|---|---|---|
|Ordered at night at least once|21.18%|21.53%|+0.35 pp (-0.43 to 1.14)|0.38|
|Night orders|0.650|0.747|+0.097 (0.067 to 0.126)|<0.001|
|Day orders|3.421|3.454|+0.033 (-0.026 to 0.091)|0.28|
|Night AOV (₹)|474.54|475.54|+0.99 (-4.21 to 6.19)|0.71|
|Margin per night order, before store (₹)|61.99|37.26|-24.73 (-25.87 to -23.59)|<0.001|
|Night margin, before store (₹)|40.30|27.82|-12.48 (-14.16 to -10.80)|<0.001|
|Total margin, before store (₹)|371.84|364.37|-7.47 (-13.77 to -1.16)|0.02|

With allocated store cost, margin per night order is ₹-8.31 (control) and ₹-32.91 (free). Each incremental night order cost about ₹129 of night margin.

**Novelty.**
NOVELTY_TABLE

The lift falls by about 4 points a week (linear trend p = 0.002). The 8-week average therefore overstates what free delivery would do from here.

**Could this be wrong?** Users in both groups share stores and riders, so the groups may not be fully independent. Only one price was tested. The last week's interval (-7% to +7%) still allows a small lasting effect. Several outcomes were tested without correction; the total-margin result (p = 0.02) is the most fragile.

## Scenarios (8 weeks, ₹25 fee for all, control-group demand)
|City|4 stores: per order / total|2 stores: per order / total|
|---|---|---|
|Bengaluru|7.01 / 65,648|34.50 / 323,248|
|Mumbai|0.28 / 2,372|31.13 / 259,972|
|Gurugram|-43.69 / -213,009|9.15 / 44,591|
|Hyderabad|-47.41 / -223,276|7.29 / 34,324|

Two-store figures assume all demand and rider costs are unchanged, so they are an upper bound, not a forecast.

## Bonus
**Do night users order more by day?** No. Day orders per week, night users: 0.432 before, 0.430 after. Others: 0.425 before, 0.430 after. The difference-in-differences is -0.007. This comparison is observational, but the randomised day-order effect above agrees.

**4-week night forecast.** Weekday average of the last 28 days, by city. A 14-day holdout gave 7.9% weighted error on daily city volumes. Weekly forecast for 23 Nov to 20 Dec: Bengaluru 1,211, Mumbai 1,104, Gurugram 642, Hyderabad 613. It is flat, assumes the current fee mix and ignores holidays. Daily values: report/night_forecast.csv.

## M7. AI judgment
**Where AI helped.** Claude wrote the cleaning SQL, analysis code, dashboard and drafts.

**How it was checked.** A separate pandas script read the raw file and matched delivered count, city net GMV, night and day AOV and refund rate. The dashboard reproduced night orders, AOV, on-time % and margin. Stage counts reconcile.

**Where it was wrong.** The first "everyone pays ₹25" scenario changed the fee but kept demand, including orders that only happened because delivery was free. It gave ₹-8.10 per night order. Using the control group's order rate gives ₹-13.49. A smaller error: mixed decimal and float money types crashed the first analysis run.
