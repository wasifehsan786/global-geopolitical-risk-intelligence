-- Daily transits with a 7-day rolling mean (blank until a full week exists)
-- and the distance from the chokepoint's 2023 normal.
with rolled as (
    select
        d.*,
        case when count(*) over w = 7 then avg(n_total)  over w end as transits_7d,
        case when count(*) over w = 7 then avg(n_tanker) over w end as tankers_7d
    from {{ ref('stg_portwatch_daily') }} as d
    window w as (partition by chokepoint_id order by date rows between 6 preceding and current row)
)
select
    r.date, r.chokepoint_id, r.chokepoint,
    r.n_container, r.n_dry_bulk, r.n_general_cargo, r.n_roro, r.n_tanker, r.n_total,
    r.capacity, r.capacity_tanker, r.capacity_container, r.capacity_dry_bulk,
    r.transits_7d,
    r.tankers_7d,
    n.normal_daily,
    n.normal_tanker,
    n.normal_capacity,
    (r.transits_7d / n.normal_daily - 1) * 100  as pct_vs_normal,
    (r.tankers_7d / n.normal_tanker - 1) * 100  as tanker_pct_vs_normal
from rolled as r
inner join {{ ref('int_chokepoint_normal') }} as n using (chokepoint_id)
