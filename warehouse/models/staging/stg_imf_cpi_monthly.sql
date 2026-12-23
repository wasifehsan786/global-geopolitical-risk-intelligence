select iso3, cast(month as date) as month, cpi_group, measure, value
from {{ source('raw', 'imf_cpi_monthly') }}
