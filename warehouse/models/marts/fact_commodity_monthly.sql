select month, commodity, commodity_group as {{ q('group') }}, unit, price
from {{ ref('stg_pinksheet_monthly') }}
