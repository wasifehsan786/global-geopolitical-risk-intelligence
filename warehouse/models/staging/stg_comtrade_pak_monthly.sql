select cast(month as date) as month, hs, product, value_usd, net_kg
from {{ source('raw', 'comtrade_pak_monthly') }}
