-- Pakistan's monthly series for the oil pass-through model: Brent in dollars
-- and rupees, the HS27 fuel import bill and the CPI index. Inflation is the
-- 12-month log change of the index. The regressions run in Python (statsmodels).
with base as (
    select
        b.month,
        b.brent_usd,
        fx.lcu_per_usd          as pkr_per_usd,
        bill.value_usd          as fuel_imports_usd,
        cpi.value               as cpi_index
    from {{ ref('int_brent_monthly') }} as b
    left join {{ ref('stg_comtrade_pak_monthly') }} as bill on bill.month = b.month and bill.hs = '27'
    left join {{ ref('stg_imf_fx_monthly') }}       as fx   on fx.month = b.month and fx.iso3 = 'PAK'
    left join {{ ref('stg_imf_cpi_monthly') }}      as cpi
        on cpi.month = b.month and cpi.iso3 = 'PAK' and cpi.cpi_group = 'All items' and cpi.measure = 'IX'
)
select
    month, brent_usd, pkr_per_usd,
    brent_usd * pkr_per_usd as brent_pkr,
    fuel_imports_usd, cpi_index,
    (ln(cpi_index) - ln(lag(cpi_index, 12) over (order by month))) * 100 as inflation_pct
from base
