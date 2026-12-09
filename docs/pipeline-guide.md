# Pipeline reference

## Data Sources

All data comes from **Basketball Reference**. Plain HTTP requests return 403; Selenium drives a headless Chromium instance with `selenium-stealth` patches to bypass bot detection.

| Script | BBR page | Output seed | Notes |
|---|---|---|---|
| `src/scraping/players.py` | Per-game roster | `dbt/seeds/players.csv` | Extracts real `bbr_id` per player |
| `src/scraping/stats.py` | Per-game full stats | `dbt/seeds/players_stats.csv` | 25 stat columns + season |
| `src/scraping/advanced_stats.py` | Advanced stats — regular + playoffs | `dbt/seeds/players_advanced_stats.csv` | `season_type` ∈ {regular, playoffs} |
| `src/scraping/teams.py` | All-time franchise summary | `dbt/seeds/team.csv` | |
| `src/scraping/contracts.py` | Current player contracts | `dbt/seeds/contracts.csv` | |
| `src/scraping/draft.py` | NBA Draft 1986–2025 | `dbt/seeds/draft.csv` | Single session, ~2 min |
| `src/scraping/player_gamelogs.py` | Per-player game logs — GmSc, opponent, result | `dbt/seeds/player_gamelogs.csv` | Resume-safe: appends per player, skips scraped |
| `src/scraping/box_scores.py` | Box scores by date (alternative) | `dbt/seeds/box_scores.csv` | Incremental by date range |
| _(static)_ | — | `dbt/seeds/team_info.csv` | 30-team reference (conference, division) |

### BBR season variable

`BBR_SEASON` in `.env` controls which season is scraped:

```
BBR_SEASON=2026   → scrapes the 2025-26 season
                    season label stored as "2025-26" in all CSVs
```

---

## dbt Models

### Staging layer (`dbt/models/staging/bbr/`)

| Model | Source seed | Description |
|---|---|---|
| `stg_bbr__players` | `players` | Roster: name, team, position, age, season |
| `stg_bbr__player_stats` | `players_stats` | 25 per-game stat columns + season |
| `stg_bbr__player_advanced_stats` | `players_advanced_stats` | PER, TS%, WS, BPM, VORP + season + season_type |
| `stg_bbr__teams` | `team` | Franchise history |
| `stg_bbr__contracts` | `contracts` | Salary data by season |
| `stg_bbr__draft` | `draft` | Draft picks with career stats |
| `stg_bbr__player_gamelogs` | `player_gamelogs` | Game log per player — GmSc, opponent, result, decimal minutes |
| `stg_bbr__box_scores` | `box_scores` | Per-player per-game box score (alternative source) |

### Intermediate layer (`dbt/models/intermediate/`)

| Model | Purpose |
|---|---|
| `int_players__deduped` | Removes per-team rows for traded players (keeps TOT/2TM/3TM aggregate) |
| `int_player_stats__season_totals` | Same de-duplication applied to stats |
| `int_player_advanced_stats__deduped` | De-duplication per season × season_type |
| `int_games__from_gamelogs` | Derives game-level entities (home/away teams, result, margin) from player logs |

### Marts layer (`dbt/models/marts/`)

| Model | Grain | Description |
|---|---|---|
| `dim_player` | 1 per player | Current team, conference, division, MD5 key from `bbr_id` |
| `dim_team` | 1 per franchise | All-time best era, conference, MD5 key from team abbreviation |
| `dim_game` | 1 per game | Game entity derived from player logs — home/away teams, result, margin |
| `dim_player_contract` | 1 per player | Current contract snapshot — salaries by season, CBA mechanism |
| `fct_player_season_stats` | player × season | Per-game averages, shooting splits |
| `fct_player_advanced_stats` | player × season × season_type | PER, WS, BPM, VORP — regular + playoffs |
| `fct_draft_class` | draft_year × pick | 40 years of draft picks + career outcomes |
| `fct_player_game_log` | player × game | Game log: stats + GmSc + opponent + result |

---

## Layer Design Decisions

### Why three layers?

- **Staging** — Only raw → clean. No business logic. Renaming `FG%` → `fg_pct`, casting strings to integers, filtering BBR's repeated header rows.
- **Intermediate** — Business logic isolated from marts. Primary example: the **traded-player problem** — BBR inserts a `TOT` row for every traded player plus one row per team. Removing duplicates here means every mart gets a guaranteed one-row-per-player view.
- **Marts** — Dimensional tables materialized as real PostgreSQL tables. These are the layer analysts query.

### Traded player handling

```
stg_bbr__player_stats:
  Player A | LAL | 15.2 pts   ← per-team row
  Player A | 2TM | 17.0 pts   ← season aggregate row (BBR 2024-25+)
  Player A | TOT | 17.0 pts   ← legacy format (pre-2024-25)

int_player_stats__season_totals:
  Player A | 2TM | 17.0 pts   ← only the aggregate row survives
```

The regex `^\d+TM$` handles both the new `2TM`/`3TM` format and falls back to `TOT` for historical data.

### Advanced stats: single table with `season_type`

Instead of separate tables for regular season and playoffs, a single `fct_player_advanced_stats` table uses a `season_type` column (`'regular'` | `'playoffs'`). This makes playoff vs. regular season comparisons a single `WHERE` filter rather than a join.

### Surrogate keys

The generate_id macro delegates to dbt_utils.generate_surrogate_key. Player identity uses the Basketball Reference slug where available.

---

## Setup

### Prerequisites

- [uv](https://docs.astral.sh/uv/) (manages Python 3.12 automatically via `.python-version`)
- PostgreSQL 14+ (or Docker Compose — see below)
- Chromium + chromedriver via snap: `sudo snap install chromium` (only for scraping)

### Install

```bash
uv sync                  # creates .venv from pyproject.toml + uv.lock
make setup               # same, plus dbt package install (dbt_utils)
```

### Configure credentials

```bash
cp .env.example .env
# Edit .env — default values work for local Docker PostgreSQL
source .env
```

### Start PostgreSQL

**Option A — Docker Compose (recommended):**
```bash
docker compose up -d
```

**Option B — WSL / local PostgreSQL:**
```bash
sudo service postgresql start
sudo -u postgres psql -c "CREATE DATABASE nba;"   # first time only
```

### Quick start — reproducible demo (no scraping)

Real seed data is generated by the scrapers and not versioned. To see the project
run end-to-end from a **fresh clone**, without scraping anything, use the demo
samples (`ci/sample_seeds/` — the same ones CI runs on):

```bash
make db-up          # docker compose up -d postgres
make demo           # copy samples → dbt deps + build + test
make dashboard      # Streamlit panel at http://localhost:8501
```

For the **full dataset**, run the scrapers (see *Data Sources*) —
`bootstrap_demo.sh` refuses to overwrite real seeds already present.

---

## Running the Pipeline

### 1 — Scrape fresh data

```bash
uv run python src/scraping/run_all.py
```

This writes all CSVs to `dbt/seeds/`. Re-run whenever you want updated stats.

> **Draft note**: `draft.py` scrapes 40 years in a single browser session (~2 minutes). Included in `run_all.py`, runs last.
>
> **Game logs note**: `player_gamelogs.py` is resume-safe — if interrupted, rerunning picks up from the last completed player. Uses incremental per-player CSV writes to avoid data loss on crashes.

### 2 — Scrape box scores (date range)

```bash
# Specific date
uv run python src/scraping/box_scores.py --date 2026-04-30

# Date range
uv run python src/scraping/box_scores.py --start 2026-10-01 --end 2026-04-30

# Yesterday (default — good for daily cron)
uv run python src/scraping/box_scores.py
```

New dates are appended; already-stored `game_id`s are never duplicated.

### 3 — Load and transform with dbt

```bash
cd dbt
uv run dbt seed         # Load CSVs into analytics_raw
uv run dbt run          # Build all views and tables
uv run dbt test         # Run 90 data quality tests
```

Or, from the repo root: `make pipeline`. The connection profile (`dbt/profiles.yml`)
is committed — it reads everything from `DBT_*` env vars with safe localhost defaults,
so no secrets live in the repo.

### Run a specific model

```bash
cd dbt
uv run dbt run --select stg_bbr__draft
uv run dbt run --select fct_player_advanced_stats+
```

### 4 — Orchestration with Dagster (optional)

```bash
make dagster            # dbt compile (manifest) + dagster dev
# UI at http://localhost:3000
```

The `nba_pipeline` job runs all scrapers then the full dbt build. Scheduled every Monday at 06:00. Each scraper accepts `--season YYYY-YY` from the Dagster partition key.

---

## Project Structure

```
├── dbt/                            # The whole dbt project, isolated from the Python code
│   ├── dbt_project.yml
│   ├── profiles.yml                # env-var based connection profile (no secrets)
│   ├── packages.yml
│   ├── seeds/                      # Raw CSV layer, written by the scrapers
│   ├── models/
│   │   ├── staging/                # stg_bbr__*, stg_cbb__*, stg_fantasy__*
│   │   ├── intermediate/           # int_* — de-duplication and join logic
│   │   └── marts/
│   │       ├── dimensions/         # dim_player, dim_team, dim_game, dim_player_contract
│   │       ├── facts/              # fct_* — queryable fact tables
│   │       └── fantasy/            # fantasy valuation + metrics views
│   ├── macros/                     # generate_id (MD5 keys), name/team normalizers
│   ├── tests/                      # Singular business-rule assertions
│   └── snapshots/                  # SCD Type 2 snapshots (contracts, rosters)
│
├── src/scraping/                   # Selenium scrapers, one per data domain
│   ├── common/                     # browser setup (selenium-stealth) + BBR parsing helpers
│   ├── players.py · stats.py · advanced_stats.py · teams.py · contracts.py
│   ├── draft.py                    # 40-year draft history, single session
│   ├── player_gamelogs.py          # Per-player logs, incremental + crash-recovery
│   ├── box_scores.py               # Per-game stats, incremental by date
│   ├── fantasy_gm.py               # FantasyGM league API (separate source)
│   └── run_all.py
│
├── orchestration/                  # Dagster: assets, jobs, schedules, sensors
├── dashboard/                      # Streamlit app (app.py) + pandas engines + smoke test
├── ci/                             # Sample seeds + generator used by GitHub Actions
├── docs/                           # decisions.md · data_model.md · fantasy_engine.md
├── scripts/bootstrap_demo.sh       # One-command demo on sample data
│
├── .github/workflows/
│   ├── ci.yml                      # PR validation: uv + dbt compile/seed/run/test
│   └── docs.yml                    # Push to master: dbt docs → GitHub Pages
│
├── docker-compose.yml              # PostgreSQL 17-alpine + healthcheck
├── Makefile                        # setup · db-up · demo · pipeline · dashboard · dagster
├── pyproject.toml                  # Dependencies (managed by uv)
├── uv.lock                         # Locked, reproducible environment
└── .env.example                    # Credential template
```

---

## Data Model

```mermaid
erDiagram
    dim_player {
        integer player_key PK
        varchar bbr_id
        varchar player_name
        varchar position
        integer age
        varchar current_team_abbr FK
    }

    dim_team {
        integer team_key PK
        varchar team_abbr
        varchar team_name
        varchar conference
        varchar division
        integer championships
    }

    dim_game {
        integer game_key PK
        date    game_date
        integer home_team_key FK
        integer away_team_key FK
        varchar home_result
        integer home_point_diff
    }

    dim_player_contract {
        integer contract_key PK
        integer player_key   FK
        integer team_key     FK
        varchar salary_2025_26
        varchar signed_using
    }

    fct_player_season_stats {
        integer fact_key    PK
        integer player_key  FK
        integer team_key    FK
        varchar season
        float   points_per_game
        float   fg_pct
    }

    fct_player_advanced_stats {
        integer fact_key    PK
        integer player_key  FK
        varchar season
        varchar season_type
        float   per
        float   win_shares
        float   bpm
        float   vorp
    }

    fct_player_game_log {
        integer game_player_key PK
        integer player_key      FK
        integer game_key        FK
        integer team_key        FK
        integer opponent_team_key FK
        date    game_date
        float   game_score
        integer pts
    }

    fct_draft_class {
        integer draft_pick_key PK
        integer player_key     FK
        integer draft_year
        integer pick
        float   win_shares
        float   vorp
        date    career_stats_as_of
    }

    dim_player ||--o{ fct_player_season_stats   : "player_key"
    dim_player ||--o{ fct_player_advanced_stats : "player_key"
    dim_player ||--o{ fct_player_game_log       : "player_key"
    dim_player ||--o{ fct_draft_class           : "player_key"
    dim_player ||--o| dim_player_contract       : "player_key"
    dim_team   ||--o{ fct_player_season_stats   : "team_key"
    dim_team   ||--o{ fct_player_game_log       : "team_key"
    dim_team   ||--o{ fct_player_game_log       : "opponent_team_key"
    dim_team   ||--o{ dim_game                  : "home_team_key"
    dim_team   ||--o{ dim_game                  : "away_team_key"
    dim_team   ||--o| dim_player_contract       : "team_key"
    dim_game   ||--o{ fct_player_game_log       : "game_key"
```

---

## Example Queries

### Top 10 players by average Game Score (road wins, ≥20 min)

```sql
SELECT
    p.player_name,
    p.current_team_abbr,
    round(avg(g.game_score)::numeric, 1) AS avg_gms,
    count(*)                             AS games
FROM analytics_marts.fct_player_game_log g
JOIN analytics_marts.dim_player p USING (player_key)
WHERE g.result     = 'W'
  AND g.home_away  = 'away'
  AND g.minutes_played >= 20
GROUP BY 1, 2
ORDER BY 3 DESC
LIMIT 10;
```

### Regular season vs. playoffs — PER and BPM (current season)

```sql
SELECT
    p.player_name,
    max(CASE WHEN a.season_type = 'regular'  THEN a.per  END) AS per_regular,
    max(CASE WHEN a.season_type = 'playoffs' THEN a.per  END) AS per_playoffs,
    max(CASE WHEN a.season_type = 'regular'  THEN a.bpm  END) AS bpm_regular,
    max(CASE WHEN a.season_type = 'playoffs' THEN a.bpm  END) AS bpm_playoffs
FROM analytics_marts.fct_player_advanced_stats a
JOIN analytics_marts.dim_player p USING (player_key)
WHERE a.season = '2025-26'
GROUP BY 1
HAVING max(CASE WHEN a.season_type = 'playoffs' THEN 1 ELSE 0 END) = 1
ORDER BY per_playoffs DESC NULLS LAST
LIMIT 15;
```

### Contract efficiency — Win Shares per million dollars

```sql
SELECT
    p.player_name,
    p.current_team_abbr,
    replace(replace(c.salary_2025_26, '$', ''), ',', '')::bigint / 1e6 AS salary_m,
    a.win_shares,
    round(
        (a.win_shares / nullif(replace(replace(c.salary_2025_26,'$',''),',','')::numeric, 0) * 1e6)::numeric,
        2
    ) AS ws_per_million
FROM analytics_marts.dim_player_contract c
JOIN analytics_marts.dim_player           p USING (player_key)
JOIN analytics_marts.fct_player_advanced_stats a ON a.player_key = p.player_key
                                                 AND a.season = '2025-26'
                                                 AND a.season_type = 'regular'
WHERE c.salary_2025_26 IS NOT NULL
ORDER BY ws_per_million DESC NULLS LAST
LIMIT 20;
```

### Draft class hit rate by round (≥3 seasons played)

```sql
SELECT
    draft_year,
    round AS draft_round,
    count(*)                                        AS total_picks,
    sum(reached_3_seasons::int)                     AS hits,
    round(avg(reached_3_seasons::int) * 100, 1)     AS hit_rate_pct,
    round(avg(COALESCE(win_shares, 0))::numeric, 1) AS avg_career_ws
FROM analytics_marts.fct_draft_class
WHERE cohort_eligible IS TRUE
GROUP BY 1, 2
ORDER BY 1 DESC, 2;
```

### Closest games of the season (smallest winning margin)

```sql
SELECT
    g.game_date,
    home.team_abbr  AS home_team,
    away.team_abbr  AS away_team,
    g.home_result,
    abs(g.home_point_diff) AS margin
FROM analytics_marts.dim_game g
JOIN analytics_marts.dim_team home ON g.home_team_key = home.team_key
JOIN analytics_marts.dim_team away ON g.away_team_key = away.team_key
WHERE g.home_point_diff IS NOT NULL
ORDER BY margin ASC
LIMIT 10;
```

---

## Design Decisions and Trade-offs

**Selenium + selenium-stealth over requests/httpx** — BBR returns 403 for non-browser user agents and serves Cloudflare challenge pages for headless browsers. `selenium-stealth` patches `navigator.webdriver`, the GPU fingerprint, and automation flags. A single `build_driver()` instance is reused across all pages in multi-page scrapers to amortize the ~8-second startup cost.

**Resume-safe game log scraper** — Scraping ~580 players takes 30–60 minutes and Chrome tabs can crash mid-run. The scraper writes each player's data immediately to CSV and tracks which `bbr_id`s are already done. Rerunning resumes automatically from the last checkpoint.

**Single browser session for draft scraper** — Scraping 40 draft year pages with separate sessions costs ~20s startup overhead each (800+ seconds total). A single session with 3s navigation sleep completes in ~2 minutes.

**Box scores as CSV seeds (current season) vs direct PostgreSQL (historical)** — A single season is ~25,000 rows (manageable CSV). Forty seasons would be ~1,000,000 rows — at that scale `dbt seed` is impractical and direct PostgreSQL writes with `materialized: incremental` are the right path.

**Single `fct_player_advanced_stats` table** — Regular season and playoff advanced stats share identical columns. A `season_type` column (instead of two separate tables) keeps model count low and makes season-type comparisons trivially easy.

**dbt Core over raw SQL scripts** — Dependency resolution (`ref()`), automated test execution, and schema documentation from the first layer. Lineage tracking and 90 automated data tests justify the overhead for a multi-model pipeline.

**PostgreSQL over DuckDB** — DuckDB would be simpler locally. PostgreSQL demonstrates a production-grade setup: schema separation, standard SQL compatibility, and compatibility with BI tools (Metabase, Superset, Evidence).

**Seeds over an ELT tool** — BBR data is scraped to CSV, not streamed. `dbt seed` keeps ingestion inside the dbt DAG so tests and documentation apply from the first layer.

---

## Documentation

| Doc | Content |
|---|---|
| [`docs/decisions.md`](decisions.md) | Troubleshooting runbook + design-decision log — 34 real problems and how they were solved (Cloudflare bypass, hash-collision IDs, PostgreSQL type inference…) |
| [`docs/data_model.md`](data_model.md) | Logical + physical data model of the `analytics_marts` schema |
| [`docs/fantasy_engine.md`](fantasy_engine.md) | Design of the fantasy valuation layer and decision engine |

dbt model-level docs are auto-published to GitHub Pages by the `docs.yml` workflow (`dbt docs generate`).

---

## Roadmap

### Near-term (ready to implement)

| Feature | Notes |
|---|---|
| Multi-season historical stats | Run scrapers with multiple `BBR_SEASON` values; `season` column already in place |
| `fct_player_career_stats` | Aggregate WS/VORP/BPM across seasons from `fct_player_advanced_stats` |
| Box scores — full season | `uv run python src/scraping/box_scores.py --start 2025-10-01 --end 2026-06-30` |

### Medium-term (needs design)

| Feature | Notes |
|---|---|
| Incremental dbt models for box scores | Replace seed approach with `materialized: incremental` + date watermark |
| Historical box scores (40 years) | ~49,200 game pages; direct PostgreSQL writes required; ~40–60h scrape time |
| Player similarity clustering | k-means on PER/TS%/BPM/VORP in a Jupyter notebook |
| Draft value model | Predict career WS from pick number + college via logistic regression |

### Long-term

| Feature | Notes |
|---|---|
| NBA Stats API integration | Official API: fewer restrictions, richer play-by-play data |
| Shot chart data | x/y coordinates not on BBR — NBA Stats API or Second Spectrum |
| Real-time game updates | Webhook or streaming ingestion during live games |
| dbt Semantic Layer | Define metrics (PPG, WS/48) once; consume in any BI tool via dbt Cloud |
