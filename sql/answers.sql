-- Q01 | Delivered item GMV in INR
select sum(gmv) as gmv from f_orders;

-- Q02 | Restaurants with paid Boost activity
select count(distinct restaurant_id) as advertisers from f_clicks;

-- Q03 | Served CTR
select sum(clicks)/sum(impressions) as ctr from daily;

-- Q04 | Share of clicks leading to at least one delivered order
select sum(converted)/sum(clicks) as conversion from daily;

-- Q05 | Billed spend in INR
select sum(cost) as spend from f_clicks;

-- Q06 | Sales-style last-click ROAS
select sum(revenue)/sum(spend) as roas, sum(revenue) as attributed_gmv from daily;

-- Q07 | Highest CTR city
select city, sum(clicks)/sum(impressions) as ctr from market
group by city order by ctr desc, city limit 1;

-- Q08 | Highest click conversion cuisine
select cuisine, sum(converted)/sum(clicks) as conversion from market
group by cuisine order by conversion desc, cuisine limit 1;

-- Q09 | Post-launch AOV by advertiser status, descriptive comparison
with a as (select distinct restaurant_id from f_clicks),
g as (select avg(items) filter(a.restaurant_id is not null) as boost_aov,
             avg(items) filter(a.restaurant_id is null) as other_aov
      from f_orders o left join a using(restaurant_id) where post_launch and status='delivered')
select *, boost_aov-other_aov as difference, boost_aov/other_aov-1 as relative from g;

-- Q10 | Kolkata low and signed change from the immediately preceding week
with w as (select week,monday,gmv,lag(gmv) over(order by week) as prior
from city_week where city='Kolkata')
select *,gmv-prior as delta,gmv/prior-1 as change from w order by gmv,week limit 1;

-- Q11 | Shares of all deduplicated attempts
select sum(cancelled)/sum(attempts) as cancellation_rate,
sum(failed)/sum(attempts) as payment_failure_rate from daily;

-- Q12 | Largest advertiser
select restaurant_id,name,sum(spend) as spend from market group by all
order by spend desc,restaurant_id limit 1;

-- Q13 | Top decile share, round headcount up and break ties on ID
with a as (select restaurant_id,sum(cost) as spend from f_clicks group by 1),
b as (select *,row_number() over(order by spend desc,restaurant_id) as pos,
ceil(count(*) over()/10) as n from a)
select sum(spend) filter(pos<=n)/sum(spend) as share,max(n) as top_count from b;

-- Q14 | National week 21 vs 20
with w as (select sum(gmv) filter(week=20) as previous,sum(gmv) filter(week=21) as current_gmv from daily)
select *,current_gmv-previous as delta,current_gmv/previous-1 as change from w;

-- Q15 | Distinct customers, same restaurant, subsequent delivery
-- First column answers the literal sequence. Second applies the paid-credit cutoff.
select count(distinct customer_id) as ever_after,
count(distinct customer_id) filter(hours<=24) as within_24h from last_touch;
