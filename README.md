# NBA Analytics

[![dbt and dashboard checks](https://github.com/henriquegilles/nba-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/henriquegilles/nba-analytics/actions/workflows/ci.yml)

**Which draft pick has the most career Win Shares in the demo?** In the [versioned sample](ci/sample_seeds/draft.csv), **David Robinson** leads with **178.7**. The sample is a subset of Basketball Reference records. 

![Top five draft picks by career Win Shares in the demo sample](docs/draft-sample.svg)

## Did #1 picks get better after their rookie year?

Plus-minus is the score difference while a player is on the court. Most #1 picks start below zero because they join one of the worst teams. Nine of the thirteen picks with at least four seasons improved after their rookie year. Anthony Edwards went from -3.2 per game to +3.1 on average. Ben Simmons is the clearest exception: +4.8 as a rookie, +0.9 afterwards.

![Rookie plus-minus vs. average of later seasons for each #1 overall pick](docs/first-picks-evolution.svg)

## Does a high pick turn a bad team around?

I followed the five worst records of each season from 2010-11 to 2022-23, the teams with the best lottery odds, for the next three seasons. 48 of the 65 cases reached the playoffs in that window. Both groups started near 27% wins. The teams that made it were winning half their games by the second season. The other 17 were still at 38% three years later.

![Win percentage of bottom-5 teams over the next three seasons, split by playoff outcome](docs/bottom5-playoffs.svg)

The chart shows the outcome, not the cause: it does not separate the draft from trades, free agency or coaching. Plus-minus also reflects teammates and opponents. Data: regular-season and playoff box scores from [NocturneBear/NBA-Data-2010-2024](https://github.com/NocturneBear/NBA-Data-2010-2024) (MIT) through 2023-24, and NBA Stats game logs for 2024-25 and 2025-26, downloaded with [this script](scripts/fetch_recent_seasons.py). Play-in games do not count as playoffs. The [chart script](scripts/draft_charts.py) also writes the [per-season plus-minus](docs/first_picks_plus_minus.csv) and the [team trajectories](docs/bottom5_trajectories.csv).

## When is it fair to evaluate a draft class?

Suppose a rookie has played one season. Counting that pick as a miss would lower the class's three-season success rate before anyone in it had a chance to play three seasons. I include a class in that comparison starting on July 1 of its third year after the draft, using the date the stats were collected. If an older file has no collection date, its picks stay out of the comparison.

A player can reach the milestone before the whole class is eligible. The [draft model](dbt/models/marts/facts/fct_draft_class.sql) keeps those two facts separate. The [regression test](dbt/models/marts/draft_outcome_unit_tests.yml) covers a rookie, a mature class, an early success and an undated record.

Python collects Basketball Reference data, dbt builds and tests the PostgreSQL models, and Streamlit serves the fantasy dashboard. Dagster handles scheduled orchestration.

## Run the demo

From a fresh clone with Docker Compose, uv, Bash and Make:

```bash
make db-up
make demo
make dashboard
```

Open http://localhost:8501. The demo loads checked-in samples without running the scrapers. Use a fresh checkout and a dedicated local database.

## Handling traded players

- **Trades:** a player can have team rows and a season total. [Season totals](dbt/models/intermediate/int_player_stats__season_totals.sql) shows how the warehouse avoids counting both.

## Explore

- [Data model and table grains](docs/data_model.md)
- [Sources, setup, orchestration and example queries](docs/pipeline-guide.md)
- [Fantasy dashboard and valuation rules](docs/fantasy_engine.md)
- [Engineering decisions and fixes](docs/decisions.md)
