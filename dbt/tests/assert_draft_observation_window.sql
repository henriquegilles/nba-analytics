select draft_pick_key
from {{ ref('fct_draft_class') }}
where (cohort_eligible is not true and reached_3_seasons is false)
   or (career_stats_as_of is null and cohort_eligible is not null)
   or (cohort_eligible and reached_3_seasons is null)
