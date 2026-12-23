-- Every focus chokepoint must have all 304 days of the 2023 normal window,
-- or its "% vs normal" would rest on a partial baseline.
select f.chokepoint, count(d.date) as days
from {{ ref('focus_chokepoints') }} as f
left join {{ ref('stg_portwatch_daily') }} as d
    on d.chokepoint = f.chokepoint
   and d.date between {{ date_lit(var('normal_start')) }} and {{ date_lit(var('normal_end')) }}
group by f.chokepoint
having count(d.date) != 304
