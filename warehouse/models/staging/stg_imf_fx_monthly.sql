select iso3, cast(month as date) as month, lcu_per_usd
from {{ source('raw', 'imf_fx_monthly') }}
