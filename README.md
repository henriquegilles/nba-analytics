# NBA Analytics

[![dbt and dashboard checks](https://github.com/henriquegilles/nba-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/henriquegilles/nba-analytics/actions/workflows/ci.yml)

**Which draft pick has the most career Win Shares in the demo?** In the [versioned sample](ci/sample_seeds/draft.csv), **David Robinson** leads with **178.7**. The sample is a subset of Basketball Reference records. 

![Top five draft picks by career Win Shares in the demo sample](docs/draft-sample.svg)

```sql
select player_name, draft_year, win_shares
from analytics_marts.fct_draft_class
where win_shares is not null
order by win_shares desc, draft_year, pick
limit 1;
```

Python collects Basketball Reference data, dbt builds and tests the PostgreSQL models, and Streamlit serves the fantasy dashboard. Dagster handles scheduled orchestration.

## Run the demo

From a fresh clone with Docker Compose, uv, Bash and Make:

```bash
make db-up
make demo
make dashboard
```

Open http://localhost:8501. The demo loads checked-in samples without running the scrapers. Use a fresh checkout and a dedicated local database.

## Two modeling decisions

- **Trades:** a player can have team rows and a season total. [Season totals](dbt/models/intermediate/int_player_stats__season_totals.sql) shows how the warehouse avoids counting both.
- **Draft outcomes:** compare three-season hit rates only for classes with a full observation window. Filter on `cohort_eligible is true`. Legacy files without a collection date have unknown eligibility.

## Explore

- [Data model and table grains](docs/data_model.md)
- [Sources, setup, orchestration and example queries](docs/pipeline-guide.md)
- [Fantasy dashboard and valuation rules](docs/fantasy_engine.md)
- [Engineering decisions and fixes](docs/decisions.md)
