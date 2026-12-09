"""Small multiples: each #1 pick's consensus rating (mean of LEBRON and DARKO), season by season.

Usage: python yearly_chart.py CONSENSUS_CSV LEBRON_CSV DARKO_CSV OUT_DIR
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

fig, axes = plt.subplots(4, 4, figsize=(13, 10), dpi=150, sharey=True)
ymin, ymax = min(cons.total.min(), prev.min()) - 0.8, max(cons.total.max(), prev.max()) + 1.2
for ax, (name, year) in zip(axes.flat, DRAFT_YEAR.items()):
    d = cons[cons.player_name == name].reset_index(drop=True)
    x = list(range(1, len(d) + 1))
    ax.axhline(0, color="#8c959f", lw=0.8)
    ax.fill_between([0, 15], 0, ymax, color=GREEN, alpha=0.04)
    ax.fill_between([0, 15], ymin, 0, color=RED, alpha=0.04)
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
fig.suptitle("#1 overall picks, season by season: impact vs. an average player", x=0.01, ha="left",
             fontsize=14, fontweight="bold")
fig.text(0.01, 0.945, "Mean of LEBRON and DARKO, in points added per 100 possessions. Above the grey line = better than an "
         "average player. ★ = 2026-27 so far (preview, will change).", fontsize=8.5, color="#57606a")
fig.text(0.01, 0.006, "Seasons with fewer than 250 regular-season minutes are skipped (injuries, a missed first season). "
         "Wall, Irving and Davis: DARKO only before 2013-14. Sources: BBall Index LEBRON, DARKO DPM (darko.app). "
         "As of Dec 9, 2026.", fontsize=6.5, color="#666666")
fig.tight_layout(rect=(0, 0.02, 1, 0.935))
fig.savefig(f"{out_dir}/first-picks-by-season.svg")
fig.savefig(f"{out_dir}/first-picks-by-season.png")
print(prev.round(2).to_dict())
