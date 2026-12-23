-- PortWatch (AIS) Hormuz counts against independently reported counts for the
-- same windows. A window is compared only when PortWatch has every day of it.
with hormuz as (
    select date, n_total from {{ ref('stg_portwatch_daily') }} where chokepoint = 'Strait of Hormuz'
),
covered as (
    select x.window_start, x.window_end, count(*) as days_with_data, sum(h.n_total) as transits
    from {{ ref('stg_hormuz_external_counts') }} as x
    inner join hormuz as h on h.date between x.window_start and x.window_end
    group by 1, 2
),
windows as (
    select
        x.*,
        {{ days_between('x.window_start', 'x.window_end') }} + 1 as days,
        coalesce(c.days_with_data, 0)                          as days_with_data,
        c.transits
    from {{ ref('stg_hormuz_external_counts') }} as x
    left join covered as c using (window_start, window_end)
)
select
    window_start, window_end, reported_transits, counter, what_is_counted, source_name, source_url,
    days,
    case when days_with_data = days then transits end                            as portwatch_transits,
    reported_transits / days                                                     as reported_per_day,
    case when days_with_data = days then transits / days end                     as portwatch_per_day,
    case when days_with_data = days then transits / reported_transits * 100 end  as portwatch_share_pct
from windows
