"""Download player game logs from NBA Stats in the columns draft_charts.py uses.

Usage: python fetch_recent_seasons.py OUT_DIR 2024-25 2025-26
Writes OUT_DIR/recent_regular_season.csv and OUT_DIR/recent_playoffs.csv.
Requires: pip install nba_api pandas
"""

import sys
import time

import pandas as pd
from nba_api.stats.endpoints import leaguegamelog

out_dir, seasons = sys.argv[1], sys.argv[2:]
COLUMNS = {
    "GAME_ID": "gameId",
    "TEAM_ABBREVIATION": "teamTricode",
    "PLAYER_NAME": "personName",
    "MIN": "minutes",
    "PTS": "points",
    "PLUS_MINUS": "plusMinusPoints",
    "FG3M": "threePointersMade",
}

for season_type, name in [
    ("Regular Season", "recent_regular_season"),
    ("Playoffs", "recent_playoffs"),
]:
    parts = []
    for season in seasons:
        logs = leaguegamelog.LeagueGameLog(
            season=season,
            player_or_team_abbreviation="P",
            season_type_all_star=season_type,
            timeout=60,
        ).get_data_frames()[0]
        logs = logs.rename(columns=COLUMNS)
        logs["season_year"] = season
        parts.append(logs[["season_year", *COLUMNS.values()]])
        print(season_type, season, len(logs), "rows,", logs.gameId.nunique(), "games")
        time.sleep(2)
    pd.concat(parts).to_csv(f"{out_dir}/{name}.csv", index=False)
