"""Small multiples: each #1 pick's consensus rating (mean of LEBRON and DARKO), season by season.

Usage: python yearly_chart.py CONSENSUS_CSV LEBRON_CSV DARKO_CSV OUT_DIR BOX_CSV...
A 3-point bonus is added: each made three above the league rate counts 0.5 extra points.
CONSENSUS_CSV comes from consensus_chart.py (completed seasons with 250+ minutes).
The 2026-27 preview is the mean of LEBRON and DARKO for players LEBRON already rates this season.
"""
import sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

cons_csv, leb_csv, dar_csv, out_dir = sys.argv[1:5]
GREEN, RED, PURPLE, INK = "#1a7f37", "#cf222e", "#8250df", "#24292f"
PREVIEW = "2026-27"
DRAFT_YEAR = {"John Wall": 2010, "Kyrie Irving": 2011, "Anthony Davis": 2012, "Anthony Bennett": 2013,
              "Andrew Wiggins": 2014, "Karl-Anthony Towns": 2015, "Ben Simmons": 2016, "Markelle Fultz": 2017,
              "Deandre Ayton": 2018, "Zion Williamson": 2019, "Anthony Edwards": 2020, "Cade Cunningham": 2021,
              "Paolo Banchero": 2022, "Victor Wembanyama": 2023, "Zaccharie Risacher": 2024, "Cooper Flagg": 2025}

cons = pd.read_csv(cons_csv).sort_values("season")
leb, dar = pd.read_csv(leb_csv), pd.read_csv(dar_csv)
names_prev = set(leb[leb.preview].player_name)
prev = pd.concat([leb[leb.preview][["player_name", "lebron"]].rename(columns={"lebron": "v"}),
                  dar[(dar.season == PREVIEW) & dar.player_name.isin(names_prev)][["player_name", "dpm"]]
                  .rename(columns={"dpm": "v"})]).groupby("player_name").v.mean()

# ---- 3-point bonus: each made three above the league rate is worth THREE_BONUS extra points ----
THREE_BONUS = 0.5  # a three counts as 3.5 points instead of 3


def to_minutes(v):
    s = str(v).strip()
    if s in ("", "nan", "None"):
        return 0.0
    if ":" in s:
        m, sec = s.split(":")[:2]
        return float(m) + float(sec) / 60
    return float(s)


box = pd.concat(pd.read_csv(f, usecols=["season_year", "personName", "minutes", "threePointersMade"])
                for f in sys.argv[5:])
box["min"] = box.minutes.map(to_minutes)
box["fg3"] = pd.to_numeric(box.threePointersMade, errors="coerce").fillna(0)
league = box.groupby("season_year").fg3.sum() / box.groupby("season_year")["min"].sum()  # threes per minute, whole league
pl = box[box.personName.isin(DRAFT_YEAR)].groupby(["personName", "season_year"])[["min", "fg3"]].sum().reset_index()
pl["fg3_per48"] = pl.fg3 / pl["min"] * 48
pl["league_per48"] = pl.season_year.map(league) * 48
pl["bonus"] = THREE_BONUS * (pl.fg3_per48 - pl.league_per48)  # ~ per 100 possessions (48 min ~ 100 possessions)
bonus = pl.set_index(["personName", "season_year"]).bonus
cons["base"] = cons.total
cons["bonus"] = [bonus.get((n, s), 0.0) for n, s in zip(cons.player_name, cons.season)]
cons["total"] = cons.base + cons.bonus
prev = pd.Series({n: v + bonus.get((n, PREVIEW), 0.0) for n, v in prev.items()})
cons.round(2).to_csv(f"{out_dir}/first_picks_three_weighted.csv", index=False)
print(cons.groupby("player_name").bonus.mean().round(2).sort_values().to_dict())

fig, axes = plt.subplots(4, 4, figsize=(13, 10), dpi=150, sharey=True)
ymin, ymax = min(cons.total.min(), prev.min()) - 0.8, max(cons.total.max(), prev.max()) + 1.2
for ax, (name, year) in zip(axes.flat, DRAFT_YEAR.items()):
    d = cons[cons.player_name == name].reset_index(drop=True)
    x = list(range(1, len(d) + 1))
    ax.axhline(0, color="#8c959f", lw=0.8)
    ax.fill_between([0, 15], 0, ymax, color=GREEN, alpha=0.04)
    ax.fill_between([0, 15], ymin, 0, color=RED, alpha=0.04)
    ax.plot(x, d.base, color="#8c959f", lw=1.0, ls="--", zorder=1)
    ax.plot(x, d.total, color=INK, lw=1.6, zorder=2)
    ax.scatter(x, d.total, c=[GREEN if v > 0 else RED for v in d.total], s=22, zorder=3)
    for xi, v in [(x[0], d.total.iloc[0]), (x[-1], d.total.iloc[-1])] if len(x) > 1 else [(x[0], d.total.iloc[0])]:
        ax.annotate(f"{v:+.1f}", (xi, v), xytext=(0, 7), textcoords="offset points", ha="center",
                    fontsize=7.5, fontweight="bold", color=GREEN if v > 0 else RED)
    if name in prev:
        px = len(d) + 1
        ax.plot([x[-1], px], [d.total.iloc[-1], prev[name]], color=PURPLE, lw=1.2, ls=":")
        ax.scatter([px], [prev[name]], marker="*", s=110, color=PURPLE, zorder=4)
        ax.annotate(f"{prev[name]:+.1f}\npreview", (px, prev[name]), xytext=(6, -4), textcoords="offset points",
                    fontsize=7, color=PURPLE, fontstyle="italic")
    first = d.season.iloc[0][:4]
    ax.set_title(f"{name} ({year})", fontsize=9.5, fontweight="bold", loc="left")
    ax.text(0.02, 0.04, f"rookie year {d.season.iloc[0]}", transform=ax.transAxes, fontsize=6.5, color="#57606a")
    ax.set_xlim(0.5, 15.5)
    ax.set_ylim(ymin, ymax)
    ax.set_xticks([1, 5, 10, 15])
    ax.tick_params(labelsize=7)
    ax.spines[["top", "right"]].set_visible(False)
for ax in axes[-1]:
    ax.set_xlabel("Season in the NBA", fontsize=8)
for ax in axes[:, 0]:
    ax.set_ylabel("Pts / 100 poss.", fontsize=8)
fig.suptitle("#1 overall picks, season by season: impact vs. an average player, with extra weight on threes", x=0.01, ha="left",
             fontsize=14, fontweight="bold")
fig.text(0.01, 0.928, "Solid line: mean of LEBRON and DARKO plus a 3-point bonus (each three above the league rate counts 3.5 points, not 3). "
         "Dashed: without the bonus.\nPoints added per 100 possessions vs. an average player; above the grey line = better than average. "
         "★ = 2026-27 so far (preview, will change).", fontsize=8.5, color="#57606a")
fig.text(0.01, 0.006, "Seasons with fewer than 250 regular-season minutes are skipped (injuries, a missed first season). "
         "Wall, Irving and Davis: DARKO only before 2013-14.\nSources: BBall Index LEBRON, DARKO DPM (darko.app), NBA box scores. "
         "3-point bonus uses per-48-minute rates as a proxy for 100 possessions. As of Dec 9, 2026.", fontsize=6.5, color="#666666")
fig.tight_layout(rect=(0, 0.02, 1, 0.92))
fig.savefig(f"{out_dir}/first-picks-by-season.svg")
fig.savefig(f"{out_dir}/first-picks-by-season.png")
print(prev.round(2).to_dict())
