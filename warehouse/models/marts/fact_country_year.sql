-- Country exposure to a Gulf energy shock, as plain ratios so every number
-- traces to its source. "From the Gulf" is an upper bound: some Saudi and UAE
-- crude leaves through Yanbu and Fujairah without crossing Hormuz.
with world as (
    select
        iso3, year,
        max(case when flow = 'M' and hs = '10'    then value_usd end) as cereal_imports_usd,
        max(case when flow = 'M' and hs = '27'    then value_usd end) as fuel_imports_usd,
        max(case when flow = 'M' and hs = '31'    then value_usd end) as fertiliser_imports_usd,
        max(case when flow = 'M' and hs = 'TOTAL' then value_usd end) as imports_usd,
        max(case when flow = 'X' and hs = '27'    then value_usd end) as fuel_exports_usd,
        max(case when flow = 'X' and hs = 'TOTAL' then value_usd end) as exports_usd
    from {{ ref('stg_comtrade_annual') }}
    where partner = 'World'
    group by iso3, year
),
gulf as (
    select iso3, year, sum(value_usd) as gulf_fuel_imports_usd
    from {{ ref('stg_comtrade_annual') }}
    where flow = 'M' and hs = '27' and is_gulf
    group by iso3, year
),
wdi as (
    select
        iso3, year,
        max(case when indicator_id = 'NY.GDP.MKTP.CD'    then value end) as gdp_usd,
        max(case when indicator_id = 'BN.CAB.XOKA.GD.ZS' then value end) as current_account_pct_gdp,
        max(case when indicator_id = 'EG.IMP.CONS.ZS'    then value end) as energy_import_dependence_pct,
        max(case when indicator_id = 'FI.RES.TOTL.MO'    then value end) as reserves_months
    from {{ ref('stg_wdi_annual') }}
    group by iso3, year
),
joined as (
    select
        w.*, g.gulf_fuel_imports_usd, d.gdp_usd, d.current_account_pct_gdp,
        d.energy_import_dependence_pct, d.reserves_months,
        g.gulf_fuel_imports_usd / d.gdp_usd * 100                                            as gulf_fuel_imports_pct_gdp,
        (w.fuel_exports_usd - w.fuel_imports_usd) / d.gdp_usd * 100                          as net_fuel_trade_pct_gdp,
        (coalesce(w.cereal_imports_usd, 0) + coalesce(w.fertiliser_imports_usd, 0)) / d.gdp_usd * 100 as food_fert_imports_pct_gdp,
        g.gulf_fuel_imports_usd / w.fuel_imports_usd * 100                                   as gulf_share_of_fuel_imports_pct,
        w.fuel_imports_usd / w.imports_usd * 100                                             as fuel_share_of_imports_pct
    from world as w
    left join gulf as g using (iso3, year)
    left join wdi as d using (iso3, year)
)
select
    j.*,
    c.country,
    case when j.gulf_fuel_imports_pct_gdp is not null then
        row_number() over (partition by j.year order by j.gulf_fuel_imports_pct_gdp desc nulls last)
    end as exposure_rank
from joined as j
inner join {{ ref('countries') }} as c using (iso3)
