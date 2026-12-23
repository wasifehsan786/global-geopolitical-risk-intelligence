select
    portid        as chokepoint_id,
    portname      as chokepoint,
    lat,
    lon,
    industry_top1 as top_cargo
from {{ source('raw', 'portwatch_chokepoints') }}
