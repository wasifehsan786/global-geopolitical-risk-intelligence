select cast(month as date) as month, commodity, {{ q('group') }} as commodity_group, unit, price
from {{ source('raw', 'pinksheet_monthly') }}
