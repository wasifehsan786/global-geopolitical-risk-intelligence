select {{ month_start('date') }} as month, avg(value) as brent_usd
from {{ ref('stg_fred_daily') }}
where series_id = 'DCOILBRENTEU'
group by 1
