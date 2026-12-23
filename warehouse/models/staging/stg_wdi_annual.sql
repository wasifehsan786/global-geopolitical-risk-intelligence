select iso3, year, indicator_id, indicator, value
from {{ source('raw', 'wdi_annual') }}
