-- Daily series used in the event study, numbered by trading day, with the
-- daily log return. Trading days are rows, so holidays never count as days.
select
    f.series_id,
    f.series,
    f.date,
    f.value,
    row_number() over (partition by f.series_id order by f.date)               as day_n,
    -- undefined (null) across a non-positive price: WTI settled at -37.63 on 20 April 2020
    case when f.value > 0 and lag(f.value) over (partition by f.series_id order by f.date) > 0
         then ln(f.value / lag(f.value) over (partition by f.series_id order by f.date)) end as log_return
from {{ ref('stg_fred_daily') }} as f
inner join {{ ref('event_price_series') }} as s using (series_id)
