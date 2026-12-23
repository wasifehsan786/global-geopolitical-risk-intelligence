-- One monthly exchange-rate series per country. IMF where it publishes one;
-- the euro (Germany) from FRED, inverted to euros per dollar; for the US, the
-- broad dollar index, since the dollar has no dollar rate.
with eur as (
    select 'DEU' as iso3, {{ month_start('date') }} as month, avg(1 / value) as lcu_per_usd
    from {{ ref('stg_fred_daily') }}
    where series_id = 'DEXUSEU'
    group by 2
),
usd as (
    select 'USA' as iso3, {{ month_start('date') }} as month, avg(value) as lcu_per_usd
    from {{ ref('stg_fred_daily') }}
    where series_id = 'DTWEXBGS'
    group by 2
)
select iso3, month, lcu_per_usd from {{ ref('stg_imf_fx_monthly') }}
union all
select iso3, month, lcu_per_usd from eur
union all
select iso3, month, lcu_per_usd from usd
