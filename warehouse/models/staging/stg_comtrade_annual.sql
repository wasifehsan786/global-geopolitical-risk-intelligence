select iso3, year, flow, hs, partner_code, partner, is_gulf, commodity, value_usd
from {{ source('raw', 'comtrade_imports') }}
