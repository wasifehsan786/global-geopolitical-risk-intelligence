-- Every event from 2019 on must reach at least one daily price move,
-- otherwise the event table and the price data have drifted apart.
select e.event_id
from {{ ref('dim_events') }} as e
left join {{ ref('fact_event_price_daily') }} as p using (event_id)
where e.date >= {{ date_lit('2019-01-01') }}
group by e.event_id
having count(p.event_id) = 0
