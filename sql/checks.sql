-- Every row must return zero violations
select 'order primary key' as test,count(*)-count(distinct order_id) as violations from f_orders
union all select 'click primary key',count(*)-count(distinct click_id) from f_clicks
union all select 'restaurant key',count(*)-count(distinct restaurant_id) from dim_restaurant
union all select 'campaign key',count(*)-count(distinct campaign_id) from dim_campaign
union all select 'calendar key',count(*)-count(distinct (city,date)) from dim_calendar
union all select 'impression grain',count(*)-count(distinct (campaign_id,date)) from f_impressions
union all select 'session grain',count(*)-count(distinct (city,date,platform,app_version)) from f_sessions
union all select 'order required',count(*) from f_orders where city is null or day is null or items is null or status is null or status not in ('delivered','cancelled','payment_failed')
union all select 'campaign restaurant',count(*) from dim_campaign anti join dim_restaurant using(restaurant_id)
union all select 'city calendar', count(*) from f_orders o anti join dim_calendar c on o.city=c.city and o.day=c.date
union all select 'click campaign',count(*) from f_clicks where in_flight is null or city is null or cost is null or cost<0
union all select 'impression campaign',count(*) from f_impressions where city is null or impressions is null or viewable_impressions>impressions
union all select 'session calendar',count(*) from f_sessions anti join dim_calendar using(city,date)
union all select 'single credit',count(*)-count(distinct order_id) from f_attribution
union all select 'same customer and store',count(*) from f_attribution t left join f_clicks c using(click_id,restaurant_id,customer_id) where c.click_ts is null or hours<=0 or hours>24
union all select 'daily grain',count(*)-count(distinct (restaurant_id,day)) from daily
union all select 'GMV tie out',abs(sum(gmv)-(select sum(gmv) from f_orders)) from daily
union all select 'spend tie out',abs(sum(spend)-(select sum(cost) from f_clicks)) from daily
union all select 'attempt tie out',abs(sum(attempts)-(select count(*) from f_orders)) from daily
union all select 'panel complete',abs(count(*)-9*26) from city_week;
