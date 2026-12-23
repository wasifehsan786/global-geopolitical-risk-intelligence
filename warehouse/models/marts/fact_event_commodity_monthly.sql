-- Event study on monthly Pink Sheet prices. Base = month before the event
-- month. Move = log change to 1 and 3 months after. Yardstick = spread of all
-- same-length changes ending in the 60 months before the event.
with events as (
    select event_id, {{ month_start('date') }} as event_month from {{ ref('dim_events') }}
),
anchor as (
    select e.event_id, c.commodity, c.commodity_group, c.month_n as event_n, c.months_in_series
    from events as e
    inner join {{ ref('int_commodity_changes') }} as c on c.month = e.event_month
    where c.month_n >= 62                -- five years of history before the event
),
spread as (
    select
        a.event_id, a.commodity, h.horizon_n,
        stddev_samp(case h.horizon_n when 1 then c.change_1m when 3 then c.change_3m end) as change_sd
    from anchor as a
    inner join {{ ref('event_horizons') }} as h on h.frequency = 'monthly'
    inner join {{ ref('int_commodity_changes') }} as c
        on c.commodity = a.commodity and c.month_n between a.event_n - 61 and a.event_n - h.horizon_n - 1
    group by 1, 2, 3
),
moves as (
    select
        a.event_id, a.commodity, a.commodity_group, h.horizon, h.horizon_n,
        bp.price as base_value, ep.price as end_value,
        ln(ep.price / bp.price) as log_move,
        s.change_sd
    from anchor as a
    inner join {{ ref('event_horizons') }} as h on h.frequency = 'monthly'
    inner join spread as s on s.event_id = a.event_id and s.commodity = a.commodity and s.horizon_n = h.horizon_n
    inner join {{ ref('int_commodity_changes') }} as bp on bp.commodity = a.commodity and bp.month_n = a.event_n - 1
    inner join {{ ref('int_commodity_changes') }} as ep on ep.commodity = a.commodity and ep.month_n = a.event_n + h.horizon_n - 1
)
select
    event_id, commodity, commodity_group as {{ q('group') }}, horizon,
    cast(horizon_n as {{ int_t() }})                           as horizon_n,
    (exp(log_move) - 1) * 100                                   as pct_change,
    log_move / nullif(change_sd, 0)                             as z,
    base_value, end_value,
    abs(log_move / nullif(change_sd, 0)) >= {{ var('z_flag') }} as unusual
from moves
