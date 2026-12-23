-- Average daily transits per month by vessel type.
with by_type as (
    {% for col, label in [('n_tanker', 'Tanker'), ('n_container', 'Container'), ('n_dry_bulk', 'Dry bulk'),
                          ('n_general_cargo', 'General cargo'), ('n_roro', 'Ro-ro')] %}
    select chokepoint_id, chokepoint, date, '{{ label }}' as vessel_type, {{ col }} as transits
    from {{ ref('stg_portwatch_daily') }}
    {% if not loop.last %}union all{% endif %}
    {% endfor %}
)
select
    t.chokepoint_id,
    t.chokepoint,
    {{ month_start('t.date') }}  as month,
    t.vessel_type,
    avg(t.transits)              as avg_daily_transits,
    count(distinct t.date)       as days,
    max(n.normal_daily)          as normal_daily
from by_type as t
inner join {{ ref('int_chokepoint_normal') }} as n using (chokepoint_id)
group by 1, 2, 3, 4
