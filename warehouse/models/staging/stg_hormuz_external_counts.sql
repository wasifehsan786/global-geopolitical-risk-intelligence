select
    cast(window_start as date) as window_start,
    cast(window_end as date)   as window_end,
    reported_transits, counter, what_is_counted, source_name, source_url
from {{ source('raw', 'hormuz_external_counts') }}
