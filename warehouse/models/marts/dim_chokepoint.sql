select
    c.chokepoint_id,
    c.chokepoint,
    c.lat,
    c.lon,
    c.top_cargo,
    f.focus_order is not null    as is_focus,
    coalesce(f.focus_order, 99)  as focus_order
from {{ ref('stg_portwatch_chokepoints') }} as c
left join {{ ref('focus_chokepoints') }} as f on f.chokepoint = c.chokepoint
