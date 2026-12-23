# Data dictionary and decisions

The official [Tomato v1 export](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832535136-tomato_ads_v1.zip) covers 6 April through 4 October 2026, inclusive. Source clocks are already IST. All monetary values use INR. No external market data is added.

## Warehouse

The input names in the first column also name unchanged DuckDB staging tables. The model definitions live in [models.sql](../sql/models.sql). A grain is what one row represents.

| Input | Grain and key | Model and fields |
|---|---|---|
| orders | One attempted checkout per order_id after deduplication | f_orders includes restaurant_id, nullable customer_id, order_ts, day, week, city_raw, city, cuisine, platform, app_version, payment_method, status, items, discount_inr, delivery_fee_inr, gmv, post_launch. |
| ad_clicks | One charged interaction per click_id | f_clicks contains restaurant_id, customer_id, campaign_id, click_ts, platform, cost, day, week, city, cuisine and in_flight. |
| ad_impressions | campaign_id and date | f_impressions contains served impressions and viewable_impressions with restaurant, market, cuisine and week. |
| campaigns | campaign_id | dim_campaign records restaurant_id, inclusive start_date and end_date, cpc_bid_inr, daily_budget_inr and objective. |
| restaurants | restaurant_id | dim_restaurant contains name, canonical city, cuisine, rating, avg_item_price, onboarded_at and city launch date. |
| sessions | city, date, platform and app_version | f_sessions adds week to session counts. Device cuts use this grain. Sessions have no restaurant or payment key. |
| calendar | city and date | dim_calendar contains week, rain_mm, is_festival and festival_name. |

| Derived relation | Definition |
|---|---|
| last_touch | One row per delivered order with any earlier same-customer, same-store click. The latest prior click wins. Hours is elapsed time. |
| f_attribution | Subset of last_touch with 0 < hours ≤ 24. |
| daily | Complete restaurant × day spine with 196,560 rows. Aggregate each fact before joining so each billing event, impression and delivery is counted once. |
| market | daily enriched with restaurant dimensions. Restaurant days without activity remain present. |
| checkout | Daily order counts, delivered value, failures and failed basket values by city, device, build and payment method. |
| city_week | 234 rows of city-week outcomes, traffic, conversion, AOV, spend and credited revenue. Each city gets equal weight in the rollout analysis. |

The compressed serving database includes daily, checkout, traffic, campaigns, weather, dim_restaurant, the market view and a results table. The latter holds reviewed study estimates and global distinct-customer counts because these measures cannot be added across segments. No order IDs, click IDs or customer IDs appear in the serving database. Aggregate reports are public demo views. The restaurant selector filters public aggregates and provides no access control.

## Quality decisions

- The export has 813,135 order rows and 811,935 unique order IDs. Keep one per ID. Prefer a known customer, then the restaurant market spelling. There were 1,195 exact repeats and five repeated IDs with differences in customer completeness or city spelling. The resulting attempts reconcile to 766,975 delivered, 32,060 cancelled and 12,900 payment failures.
- Respect the original city string in city_raw. Use the restaurant's city for market grouping. In this export, 84 retained attempts say Bangalore, 81 Bombay, 100 Calcutta and 102 New Delhi. The analyst maps these to Bengaluru, Mumbai, Kolkata and Delhi respectively. These labels refer to the same markets for this analysis. No imputation of individual locations.
- The 397 attempts with missing customer IDs count toward totals and failure rates. Of these, 382 were delivered. They cannot receive click credit. Never match two missing identities.
- Keep all 804,876 unique paid clicks in the invoice totals. Flag 368 outside campaign dates worth ₹3,560.54. This includes 36 clicks before their market launch worth ₹337.97. The natural experiment follows published launch dates. The trimmed estimate drops the weeks immediately before both launches. Very small pre-launch denominators make week 8 ROAS unstable.
- [20 warehouse checks](../sql/checks.sql) test keys, required fields, relationships, attribution, balanced panels and total reconciliation. The build stops on any violation. [Saved check results](../analysis/checks.json) pair each check with its violation count.

## Metric contract

| Metric | Rule and rationale |
|---|---|
| GMV | Delivered items_value_inr before discounts. Delivery fees are separate. GMV describes food value, not platform earnings, profit or the amount charged after coupons. Exclude cancellations and failed payments. |
| AOV | Delivered GMV divided by delivered orders. Pool deliveries rather than averaging restaurant averages. |
| Ad spend and CPC | Sum cost_inr for all recorded clicks. Realised CPC is spend per click. Use the recorded cost even when it differs from the bid. |
| CTR | Total clicks divided by served impressions. This describes exposure across all served ads. Viewable impressions are a separate metric. |
| Attribution | Same customer and restaurant, latest strictly earlier click within 24 hours, break ties on click ID. A day permits delayed checkout while limiting accidental matches. GMV attaches to the order date, ad credit to the click date. Final-day clicks have shorter follow-up. |
| Click conversion | Distinct credited clicks divided by all clicks. Multiple deliveries may share a click. There are 42,150 converting clicks and 42,176 credited deliveries. |
| ROAS | Attributed delivered item GMV divided by paid click spend. The sales reconstruction is an assumption because the original team did not document an exact window. |
| Incremental ROAS | Estimated city-level incremental GMV divided by observed treated-market spend for the same eight weeks. See [methods](methods.md). |
| Funnel conversion | Delivered orders divided by sessions. One person may have multiple sessions or deliveries. |
| Failure and cancellation rates | Each status count divided by all distinct attempted orders. |
| Advertiser and active campaign | A paying advertiser has at least one paid click. A campaign is scheduled on each inclusive start to end date. A city launch does not mean all restaurants started that day. |
| Week | Monday through Sunday. Numbered from 1 on 6 April. Week 21 starts 24 August, not the 21st ISO week of the year. |
| Empty denominators | Return null or a dash. Use ratios of totals, without averaging row percentages. |
| Q9 | Post-launch uses each city’s eligibility date and advertiser status over the whole export. Compare advertised and other restaurants descriptively. |
| Q13 | Rank spend descending, break ties by store ID and round the top 10% of 411 up to 42 restaurants. |
| Q15 | The wording asks for any subsequent delivery. Count each customer once with no upper time limit in the export. Also report the 24-hour subset so the paid-credit interpretation is auditable. |

[Analyst metric catalog](../app/metrics.yml) · [All 15 queries](../sql/answers.sql) · [Answer table](../analysis/answers.csv)
