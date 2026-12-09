# NBA Analytics

[![dbt and dashboard checks](https://github.com/henriquegilles/nba-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/henriquegilles/nba-analytics/actions/workflows/ci.yml)

**Which draft pick has the most career Win Shares in the demo?** In the [versioned sample](ci/sample_seeds/draft.csv), **David Robinson** leads with **178.7**. The sample is a subset of Basketball Reference records. 

![Top five draft picks by career Win Shares in the demo sample](docs/draft-sample.svg)

## How did #1 picks evolve after their rookie year?

Plus-minus is the score difference while a player is on the court. Most #1 picks start below zero: they join the worst team in the league. Anthony Edwards went from -3.2 per game as a rookie to +5.5 in his fourth season. Ben Simmons started at +4.8 and was at -2.5 by his sixth. Each line is one #1 overall pick from 2010 to 2023, aligned by season in the league instead of calendar year.

![Average plus-minus per game of #1 overall picks by season since their rookie year](docs/first-picks-evolution.svg)

Plus-minus also reflects teammates and opponents, so a jump often follows a better roster. Data: regular-season box scores from [NocturneBear/NBA-Data-2010-2024](https://github.com/NocturneBear/NBA-Data-2010-2024) (MIT). The [chart script](scripts/rookie_chart.py) also writes the [per-season table](docs/first_picks_plus_minus.csv). Seasons with fewer than 10 games are skipped, so an injury year does not count as a season.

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
