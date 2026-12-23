-- Red Sea route against the Cape of Good Hope, monthly. Suez and Bab el-Mandeb
-- count largely the same ships, so the Red Sea route uses Bab el-Mandeb alone.
with monthly as (
    select
        case chokepoint when 'Cape of Good Hope' then 'Cape route' else 'Red Sea route' end as route,
        chokepoint,
        {{ month_start('date') }} as month,
        avg(n_total)              as avg_daily
    from {{ ref('stg_portwatch_daily') }}
    where chokepoint in ('Bab el-Mandeb Strait', 'Cape of Good Hope')
    group by 1, 2, 3
),
normal as (
    select route, avg(avg_daily) as normal
    from monthly
    where month between {{ date_lit(var('normal_start')) }} and {{ date_lit(var('normal_end')) }}
    group by route
)
select m.route, m.chokepoint, m.month, m.avg_daily, n.normal,
       (m.avg_daily / n.normal - 1) * 100 as pct_vs_normal
from monthly as m
inner join normal as n using (route)
