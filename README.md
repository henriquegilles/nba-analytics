# NBA Analytics

[![dbt and dashboard checks](https://github.com/henriquegilles/nba-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/henriquegilles/nba-analytics/actions/workflows/ci.yml)

An end-to-end NBA data pipeline: Python scrapers collect Basketball Reference data, dbt builds and tests dimensional models in PostgreSQL, Dagster schedules the runs and a Streamlit dashboard serves a fantasy basketball engine. The charts below come from the pipeline's demo sample and from public box scores.

**Stack:** Python · PostgreSQL · dbt Core · Dagster · Streamlit · GitHub Actions

**Which draft pick has the most career Win Shares in the demo?** The [versioned sample](ci/sample_seeds/draft.csv) holds the full 1987 draft and the first 39 picks of 1988, taken from Basketball Reference. **David Robinson**, the #1 pick in 1987, leads with **178.7** Win Shares. Reggie Miller, picked 11th in the same draft, is right behind at 174.4. [Chart script](scripts/draft_sample_chart.py).

![Top five career Win Shares in the demo sample, 1987 draft and first 39 picks of 1988](docs/draft-sample.svg)

## #1 picks drafted 2015-2023: rookie year vs. now

Each line goes from a player's rookie year (hollow dot) to **now** (filled dot), the average of his two most recent seasons. The 2026-27 season in progress counts as a preview, so for most players "now" is 2025-26 plus 2026-27 so far.

The rating is the mean of two all-in-one metrics, [LEBRON](https://www.bball-index.com/lebron-database/) (BBall Index) and [DARKO DPM](https://www.darko.app/), plus a **3-point bonus**. Both metrics estimate how many points per 100 possessions a player adds compared with an average player, and they already count a three as 3 points. I add extra weight on top: each made three above the league rate counts 3.5 points instead of 3.

**Why weight threes more?** The modern NBA is built around spacing. A player who does not shoot from three lets his defender leave him and help near the basket, so the rest of the lineup faces crowded driving lanes. A non-shooter can expose his team even on nights when his own numbers look fine. The league has moved in this direction: in these box scores, teams made 6.5 threes per game in 2010-11 and 13.3 in 2025-26. The bonus is a judgment call I state openly, separate from LEBRON and DARKO.

- **Victor Wembanyama** went from +4.4 as a rookie to +7.7 now. **Preview:** +8.3 after 23 games of 2026-27. This covers part of the season and will change.
- **Cade Cunningham** made the biggest jump, from -1.3 to +3.9.
- **Ben Simmons** is the clearest decline, from +0.9 to -1.0. His defense stays positive (+1.7), but his offense is at -2.7.
- **Anthony Edwards** is at +4.4, but the two metrics disagree: DARKO puts him much higher than LEBRON.

![#1 picks drafted 2015-2023: rookie year vs. now](docs/first-picks-evolution.svg)

*Deandre Ayton's two dots almost touch because he barely changed: -1.79 as a rookie, -1.64 now, a change of +0.15.*

How it is calculated: a season counts only with 250+ regular-season minutes, including 2026-27. Edwards (4 games) and Banchero (2 games) have not played enough this season, so their "now" uses their last two completed seasons. Simmons and Fultz are not playing in 2026-27. Simmons missed his first season, so his rookie year is 2017-18. DARKO values are each player's rating at the end of the season, or the latest rating for 2026-27. 3-point bonus = 0.5 × (player's threes per 48 minutes − league threes per 48 minutes), using 48 minutes as a stand-in for 100 possessions. EPM was considered but left out: its terms do not allow collecting the data with scripts. [Per-season values](docs/first_picks_2015_2023.csv) · [LEBRON data](docs/first_picks_lebron.csv) · [DARKO data](docs/first_picks_darko.csv) · [chart script](scripts/arrow_chart.py). Data as of December 9, 2026.

## Does a high pick turn a bad team around?

I followed the five worst records of each season from 2010-11 to 2022-23, the teams with the best lottery odds, for the next three seasons. 48 of the 65 cases reached the playoffs in that window. Both groups started near 27% wins. The teams that made it were winning half their games by the second season. The other 17 were still at 38% three years later.

![Win percentage of bottom-5 teams over the next three seasons, split by playoff outcome](docs/bottom5-playoffs.svg)

The chart shows the outcome, not the cause: it does not separate the draft from trades, free agency or coaching. Data: regular-season and playoff box scores from [NocturneBear/NBA-Data-2010-2024](https://github.com/NocturneBear/NBA-Data-2010-2024) (MIT) through 2023-24, and NBA Stats game logs for 2024-25 and 2025-26, downloaded with [this script](scripts/fetch_recent_seasons.py). Play-in games do not count as playoffs. The [chart script](scripts/draft_charts.py) also writes the [team trajectories](docs/bottom5_trajectories.csv).

## Engineering decisions

### When is it fair to evaluate a draft class?

Suppose a rookie has played one season. Counting that pick as a miss would lower the class's three-season success rate before anyone in it had a chance to play three seasons. I include a class in that comparison starting on July 1 of its third year after the draft, using the date the stats were collected. If an older file has no collection date, its picks stay out of the comparison.

A player can reach the milestone before the whole class is eligible. The [draft model](dbt/models/marts/facts/fct_draft_class.sql) keeps those two facts separate. The [regression test](dbt/models/marts/draft_outcome_unit_tests.yml) covers a rookie, a mature class, an early success and an undated record.

### Traded players

A traded player has one row per team plus a season-total row. Summing every row would count his season twice. [Season totals](dbt/models/intermediate/int_player_stats__season_totals.sql) keeps one row per player and season.

## Run the demo

From a fresh clone with Docker Compose, uv, Bash and Make:

```bash
make db-up
make demo
make dashboard
```

Open http://localhost:8501. The demo loads checked-in samples without running the scrapers. Use a fresh checkout and a dedicated local database.

## Explore

- [Data model and table grains](docs/data_model.md)
- [Sources, setup, orchestration and example queries](docs/pipeline-guide.md)
- [Fantasy dashboard and valuation rules](docs/fantasy_engine.md)
- [Engineering decisions and fixes](docs/decisions.md)
- [How to rebuild the charts](scripts/README.md)
