-- Event study on daily prices. Base = last close before the event. Move =
-- log change to the 1st, 5th and 20th trading day on or after the event date.
-- Yardstick = standard deviation of daily log returns on trading days -260 to
-- -21 before the event, scaled by the square root of the horizon; blank when
-- that window contains an undefined return (a negative price).
with events as (
    select event_id, date as event_date from {{ ref('dim_events') }}
),
base as (
    select e.event_id, p.series_id, max(p.day_n) as base_n
    from events as e
    inner join {{ ref('int_price_returns') }} as p on p.date < e.event_date
    group by 1, 2
    having max(p.day_n) >= 261          -- a full year of history before the event
),
spread as (
    -- no yardstick if any return in the window is undefined
    select b.event_id, b.series_id,
           case when count(*) = count(p.log_return) then stddev_samp(p.log_return) end as daily_sd
    from base as b
    inner join {{ ref('int_price_returns') }} as p
        on p.series_id = b.series_id and p.day_n between b.base_n - 259 and b.base_n - 20
    group by 1, 2
),
moves as (
    select
        b.event_id, b.series_id, bp.series, h.horizon, h.horizon_n,
        bp.value as base_value, ep.value as end_value, ep.date as end_date,
        case when ep.value > 0 and bp.value > 0 then ln(ep.value / bp.value) end as log_move,
        s.daily_sd
    from base as b
    inner join spread as s using (event_id, series_id)
    inner join {{ ref('event_horizons') }} as h on h.frequency = 'daily'
    inner join {{ ref('int_price_returns') }} as bp on bp.series_id = b.series_id and bp.day_n = b.base_n
    inner join {{ ref('int_price_returns') }} as ep on ep.series_id = b.series_id and ep.day_n = b.base_n + h.horizon_n
)
select
    event_id, series_id, series, horizon,
    cast(horizon_n as {{ int_t() }})                                  as horizon_n,
    (exp(log_move) - 1) * 100                                          as pct_change,
    log_move / nullif(daily_sd * sqrt(horizon_n), 0)                   as z,
    base_value, end_value, end_date,
    abs(log_move / nullif(daily_sd * sqrt(horizon_n), 0)) >= {{ var('z_flag') }} as unusual
from moves
