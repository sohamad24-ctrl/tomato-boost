-- Source timestamps are already local IST. One analysis week starts each Monday.
create or replace macro wk(d) as (1 + (cast(d as date)-date '2026-04-06') // 7);
create or replace table dim_restaurant as
select *, case when city in ('Bengaluru','Chennai','Pune','Hyderabad')
    then date '2026-06-01' else date '2026-07-27' end as launch
from restaurants;
create or replace table dim_campaign as select * from campaigns;
create or replace table dim_calendar as select *, wk(date) as week from calendar;

-- An order ID identifies an attempt. Prefer a known customer over a missing one.
-- The restaurant dimension supplies the common market key, preserving the source alias.
create or replace table f_orders as
select o.* exclude(city,items_value_inr), o.city as city_raw, r.city, r.cuisine,
       o.items_value_inr::decimal(12,2) as items, o.order_ts::date as day,
       wk(o.order_ts) as week, o.order_ts::date >= r.launch as post_launch,
       if(status='delivered',items,0) as gmv
from orders o left join dim_restaurant r using(restaurant_id)
qualify row_number() over(partition by order_id order by o.customer_id nulls last,
      o.city=r.city desc,o.city)=1;

create or replace table f_clicks as
select a.* exclude(cost_inr),cost_inr::decimal(10,2) as cost, click_ts::date as day,
       wk(click_ts) as week, r.city,r.cuisine,
       click_ts::date between start_date and end_date as in_flight
from ad_clicks a left join dim_campaign c using(campaign_id,restaurant_id)
left join dim_restaurant r using(restaurant_id);

create or replace table f_impressions as
select i.*, c.restaurant_id, r.city, r.cuisine, wk(date) as week
from ad_impressions i left join dim_campaign c using(campaign_id)
left join dim_restaurant r using(restaurant_id);

-- Each delivery gets at most one click. Tie break on the largest click ID.
create or replace table last_touch as
select o.order_id,o.customer_id,o.restaurant_id,o.gmv,o.order_ts,c.click_id,c.click_ts,
       epoch(o.order_ts-c.click_ts)/3600 as hours
from f_orders o join f_clicks c using(customer_id,restaurant_id)
where o.status='delivered' and o.order_ts>c.click_ts
qualify row_number() over(partition by order_id order by c.click_ts desc,c.click_id desc)=1;

create or replace table f_attribution as select * from last_touch where hours<=24;
create or replace table f_sessions as select *, wk(date) as week from sessions;

-- Build a complete calendar before joining facts at their common restaurant-day grain.
create or replace table daily as
with o as (
 select restaurant_id, day, count(*) attempts, countif(status='delivered') orders,
 countif(status='cancelled') cancelled, countif(status='payment_failed') failed, sum(gmv) gmv
 from f_orders group by all
), a as (
 select restaurant_id,day,count(*) clicks,sum(cost) spend from f_clicks group by all
), i as (
 select restaurant_id,date as day,sum(impressions) impressions,sum(viewable_impressions) viewable
 from f_impressions group by all
), t as (
 select restaurant_id,click_ts::date as day,count(distinct click_id) converted,
 count(*) attributed_orders,sum(gmv) revenue from f_attribution group by all
), grid as (
 select r.restaurant_id,c.date as day,c.week from dim_restaurant r join dim_calendar c using(city)
)
select day,week,restaurant_id,coalesce(attempts,0) attempts,coalesce(orders,0) orders,
 coalesce(cancelled,0) cancelled,coalesce(failed,0) failed,coalesce(gmv,0) gmv,
 coalesce(clicks,0) clicks,coalesce(spend,0) spend,coalesce(impressions,0) impressions,
 coalesce(viewable,0) viewable,coalesce(converted,0) converted,
 coalesce(attributed_orders,0) attributed_orders,coalesce(revenue,0) revenue
from grid left join o using(restaurant_id,day) left join a using(restaurant_id,day)
left join i using(restaurant_id,day) left join t using(restaurant_id,day)
order by restaurant_id,day;

create or replace view market as select * from daily join dim_restaurant using(restaurant_id);
create or replace table checkout as
select day,week,city,platform,app_version,payment_method,count(*) attempts,
countif(status='delivered') orders,countif(status='cancelled') cancelled,
countif(status='payment_failed') failed,sum(gmv) gmv,
sum(if(status='payment_failed',items,0)) failed_value
from f_orders group by all order by city,day,platform,app_version,payment_method;

create or replace view city_week as
with s as (select city,week,sum(sessions) traffic from f_sessions group by all),
m as (select city,week,launch,min(day) as monday,sum(gmv) gmv,sum(orders) orders,
sum(spend) spend,sum(revenue) revenue,sum(attempts) attempts,sum(failed) failed
from market group by all)
select *,orders/traffic as cvr,gmv/orders as aov from m join s using(city,week);
