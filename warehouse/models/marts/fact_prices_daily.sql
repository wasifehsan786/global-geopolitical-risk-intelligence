select date, series_id, series, unit, value
from {{ ref('stg_fred_daily') }}
where date >= {{ date_lit('2019-01-01') }}
