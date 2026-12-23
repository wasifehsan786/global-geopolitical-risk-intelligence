select
    event_id, date, event, category, region, channel, chokepoint, source_name, source_url,
    extract(year from date) as year,
    coalesce({{ days_between('lag(date) over (order by date, event_id)', 'date') }} <= 28, false) as overlaps_previous,
    cast(substr(event_id, 2) as {{ int_t() }}) as event_order
from {{ ref('stg_events') }}
