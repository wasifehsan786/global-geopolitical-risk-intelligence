-- Each chokepoint's "normal": average daily transits 1 Jan to 31 Oct 2023,
-- the last stretch before the Red Sea attacks and the Hormuz closure.
select
    chokepoint_id,
    chokepoint,
    avg(n_total)  as normal_daily,
    avg(n_tanker) as normal_tanker,
    avg(capacity) as normal_capacity
from {{ ref('stg_portwatch_daily') }}
where date between {{ date_lit(var('normal_start')) }} and {{ date_lit(var('normal_end')) }}
group by chokepoint_id, chokepoint
