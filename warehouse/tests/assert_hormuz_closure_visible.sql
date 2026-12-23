-- Sanity check on the headline: after the 1 March 2026 closure, Hormuz traffic
-- must sit far below normal. If this fails, the data or the method broke.
select max(pct_vs_normal) as worst_case
from {{ ref('fact_chokepoint_daily') }}
where chokepoint = 'Strait of Hormuz'
  and date between {{ date_lit('2026-03-15') }} and {{ date_lit('2026-04-15') }}
having max(pct_vs_normal) > -50
