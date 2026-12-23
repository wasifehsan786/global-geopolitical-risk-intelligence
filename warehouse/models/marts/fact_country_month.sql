-- Monthly inflation (all items and three groups) and exchange rates for the
-- nine countries, with the exchange rate indexed to February 2026 = 100.
with inflation as (
    select iso3, month, value as cpi_yoy_pct
    from {{ ref('stg_imf_cpi_monthly') }}
    where cpi_group = 'All items' and measure = 'YOY_PCH_PA_PT'
),
cpi_groups as (
    select
        iso3, month,
        max(case when cpi_group = 'Food'               then value end) as food_cpi_yoy_pct,
        max(case when cpi_group = 'Housing and energy' then value end) as housing_energy_cpi_yoy_pct,
        max(case when cpi_group = 'Transport'          then value end) as transport_cpi_yoy_pct
    from {{ ref('stg_imf_cpi_monthly') }}
    where measure = 'YOY_PCH_PA_PT' and cpi_group != 'All items'
    group by iso3, month
),
fx as (
    select iso3, month, lcu_per_usd from {{ ref('int_fx_monthly') }}
),
fx_base as (
    select iso3, lcu_per_usd as fx_base from fx where month = {{ date_lit(var('shock_base_month')) }}
),
keys as (
    select iso3, month from inflation
    union distinct
    select iso3, month from cpi_groups
    union distinct
    select iso3, month from fx
)
select
    k.iso3, k.month,
    i.cpi_yoy_pct, g.food_cpi_yoy_pct, g.housing_energy_cpi_yoy_pct, g.transport_cpi_yoy_pct,
    f.lcu_per_usd,
    f.lcu_per_usd / b.fx_base * 100 as fx_index_feb26,
    c.country,
    case when k.iso3 = 'USA' then 'Broad dollar index (USD)' else 'Local currency per USD' end as fx_basis
from keys as k
inner join {{ ref('countries') }} as c using (iso3)
left join inflation as i on i.iso3 = k.iso3 and i.month = k.month
left join cpi_groups as g on g.iso3 = k.iso3 and g.month = k.month
left join fx        as f on f.iso3 = k.iso3 and f.month = k.month
left join fx_base   as b on b.iso3 = k.iso3
where k.month >= {{ date_lit('2019-01-01') }}
