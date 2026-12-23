-- Pink Sheet prices numbered month by month, with the log change over the
-- next 1 and 3 months. The event study's yardstick is the spread of these.
select
    commodity,
    commodity_group,
    month,
    price,
    row_number() over (partition by commodity order by month)               as month_n,
    count(*) over (partition by commodity)                                  as months_in_series,
    ln(lead(price, 1) over (partition by commodity order by month) / price) as change_1m,
    ln(lead(price, 3) over (partition by commodity order by month) / price) as change_3m
from {{ ref('stg_pinksheet_monthly') }}
