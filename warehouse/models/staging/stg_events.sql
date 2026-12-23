select
    event_id,
    cast(date as date)                                     as date,
    event, category, region, channel,
    case when chokepoint = '' then null else chokepoint end as chokepoint,
    source_name,
    source_url
from {{ source('raw', 'events') }}
