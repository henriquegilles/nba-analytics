"""Average plus-minus per game of each #1 overall pick, by season since the rookie year.

Usage: python rookie_chart.py OUT_DIR box1.csv box2.csv box3.csv
Data: NocturneBear/NBA-Data-2010-2024 (MIT), regular-season box scores.
"""
import sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

FIRST_PICKS = {  # draft year -> #1 overall pick
    2010: "John Wall", 2011: "Kyrie Irving", 2012: "Anthony Davis",
    2013: "Anthony Bennett", 2014: "Andrew Wiggins", 2015: "Karl-Anthony Towns",
    2016: "Ben Simmons", 2017: "Markelle Fultz", 2018: "Deandre Ayton", 2019: "Zion Williamson", 2020: "Anthony Edwards",
    2021: "Cade Cunningham", 2022: "Paolo Banchero", 2023: "Victor Wembanyama",
}
HIGHLIGHT = {"Anthony Davis", "Karl-Anthony Towns", "Anthony Edwards", "Victor Wembanyama", "Ben Simmons"}

out_dir, files = sys.argv[1], sys.argv[2:]
cols = ["season_year", "personName", "minutes", "plusMinusPoints"]
df = pd.concat(pd.read_csv(f, usecols=cols) for f in files)
df = df[df.personName.isin(FIRST_PICKS.values()) & df.minutes.notna() & (df.minutes.astype(str).str.strip() != "")]

per_season = df.groupby(["personName", "season_year"]).agg(games=("plusMinusPoints", "size"), ppg=("plusMinusPoints", "mean")).reset_index()
per_season = per_season[per_season.games >= 10]  # ignore near-empty seasons
per_season["season_no"] = per_season.groupby("personName").season_year.rank(method="dense").astype(int)
per_season.to_csv(f"{out_dir}/first_picks_plus_minus.csv", index=False)

fig, ax = plt.subplots(figsize=(10, 5.6), dpi=150)
palette = ["#1d428a", "#c8102e", "#f58426", "#007a33", "#5a2d81"]
color_of = {n: palette[i] for i, n in enumerate(sorted(HIGHLIGHT))}
for year, name in FIRST_PICKS.items():
    d = per_season[per_season.personName == name].sort_values("season_no")
    if d.empty:
        continue
    hi = name in HIGHLIGHT
    ax.plot(d.season_no, d.ppg, marker="o" if hi else None, lw=2.4 if hi else 1.2,
            color=color_of.get(name, "#b0b0b0"), alpha=1 if hi else 0.8, zorder=3 if hi else 1)
    last = d.iloc[-1]
    offset = {"Paolo Banchero": (4, -11), "Victor Wembanyama": (-6, 12), "Cade Cunningham": (4, 6)}.get(name, (4, 0))
    ax.annotate(f"{name.split()[-1]} ({year})", (last.season_no, last.ppg), xytext=offset,
                textcoords="offset points", va="center", fontsize=8,
                color=color_of.get(name, "#888888"), fontweight="bold" if hi else "normal")

ax.set_title("#1 overall picks: average plus-minus per game by season (2010–2024)", loc="left", fontsize=13, fontweight="bold")
ax.set_xlabel("Season in the NBA (1 = rookie year)")
ax.set_ylabel("Average plus-minus per game")
ax.axhline(0, color="#333333", lw=0.8)
ax.set_xticks(range(1, int(per_season.season_no.max()) + 1))
ax.grid(axis="y", alpha=0.3)
ax.spines[["top", "right"]].set_visible(False)
fig.text(0.01, 0.01, "Regular season only. Each point is a season with 10+ games played; seasons lost to injury are skipped. Source: NocturneBear/NBA-Data-2010-2024 (MIT).",
         fontsize=7, color="#666666")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(f"{out_dir}/first-picks-evolution.svg")
fig.savefig(f"{out_dir}/first-picks-evolution.png")
print(per_season.groupby("personName").agg(seasons=("season_no", "max"), rookie=("ppg", "first"), best=("ppg", "max")).round(1))
