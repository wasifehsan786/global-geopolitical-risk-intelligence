select cast(date as date) as date, series_id, series, unit, value
from {{ source('raw', 'fred_daily') }}
