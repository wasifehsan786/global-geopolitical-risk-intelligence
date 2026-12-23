select
    cast(date as date)        as date,
    chokepoint_id,
    chokepoint,
    n_container, n_dry_bulk, n_general_cargo, n_roro, n_tanker, n_total,
    capacity, capacity_tanker, capacity_container, capacity_dry_bulk
from {{ source('raw', 'portwatch_daily') }}
