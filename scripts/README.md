# Chart scripts

These scripts build the charts in the main README. They run outside the dbt pipeline and need a few extra packages:

```bash
pip install pandas matplotlib nba_api
```

| Chart | Script | Inputs |
|---|---|---|
| Career Win Shares in the demo sample | `draft_sample_chart.py` | `ci/sample_seeds/draft.csv` |
| #1 picks: rookie year vs. now | `arrow_chart.py` | `docs/first_picks_lebron.csv`, `docs/first_picks_darko.csv`, box scores |
| Bottom-5 teams and the playoffs | `draft_charts.py` | box scores, playoff box scores |

## Data

- **Box scores, 2010-11 to 2023-24:** [NocturneBear/NBA-Data-2010-2024](https://github.com/NocturneBear/NBA-Data-2010-2024) (MIT). Download the regular-season and playoff CSVs.
- **Box scores, 2024-25 onward:** `python scripts/fetch_recent_seasons.py OUT_DIR 2024-25 2025-26 2026-27` (NBA Stats game logs).
- **DARKO DPM:** `python scripts/darko_fetch.py docs/first_picks_darko.csv` reads DARKO's public endpoint. DARKO allows noncommercial reuse with credit.
- **LEBRON:** `docs/first_picks_lebron.csv` keeps only the #1 picks, copied from the free [BBall Index LEBRON ratings](https://www.bball-index.com/lebron-database/). Rows with `preview=true` belong to the season in progress.

## Example

```bash
python scripts/draft_sample_chart.py ci/sample_seeds/draft.csv docs
python scripts/arrow_chart.py docs/first_picks_lebron.csv docs/first_picks_darko.csv docs \
  data/regular_season_box_scores_2010_2024_part_1.csv \
  data/regular_season_box_scores_2010_2024_part_2.csv \
  data/regular_season_box_scores_2010_2024_part_3.csv \
  data/recent_regular_season.csv
python scripts/draft_charts.py docs \
  data/play_off_box_scores_2010_2024.csv,data/recent_playoffs.csv \
  data/regular_season_box_scores_2010_2024_part_*.csv data/recent_regular_season.csv
```

Each script writes an SVG for the README and a PNG preview. Only the SVGs are committed.
