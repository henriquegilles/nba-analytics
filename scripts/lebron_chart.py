"""Dumbbell chart: each #1 pick's rookie LEBRON vs. the average of later seasons.

Usage: python lebron_chart.py docs/first_picks_lebron.csv OUT_DIR
Data: BBall Index LEBRON ratings (bball-index.com), 2013-14 onward. The CSV keeps
only the #1 picks. Rows with preview=true come from the season in progress.
"""
import sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

csv, out_dir = sys.argv[1], sys.argv[2]
GREEN, RED, GREY, PURPLE = "#1a7f37", "#cf222e", "#9a9a9a", "#8250df"
MIN_MINUTES, MIN_SEASONS = 250, 3
DRAFT_YEAR = {"Anthony Bennett": 2013, "Andrew Wiggins": 2014, "Karl-Anthony Towns": 2015, "Ben Simmons": 2016,
              "Markelle Fultz": 2017, "Deandre Ayton": 2018, "Zion Williamson": 2019, "Anthony Edwards": 2020,
              "Cade Cunningham": 2021, "Paolo Banchero": 2022, "Victor Wembanyama": 2023,
              "Zaccharie Risacher": 2024, "Cooper Flagg": 2025}

df = pd.read_csv(csv)
done = df[~df.preview & (df.minutes >= MIN_MINUTES)].sort_values("season")
preview = df[df.preview].set_index("player_name")

rows = []
for name, year in DRAFT_YEAR.items():
    d = done[done.player_name == name]
    later = d.iloc[1:]
    rows.append(dict(name=name, year=year, rookie=d.lebron.iloc[0], seasons=len(d),
                     later=later.lebron.mean() if len(later) else None,
                     preview=preview.lebron.get(name), preview_gp=preview.gp.get(name)))
dumb = pd.DataFrame(rows)
mature = dumb[dumb.seasons >= MIN_SEASONS].assign(change=lambda x: x.later - x.rookie).sort_values("change")
young = dumb[dumb.seasons < MIN_SEASONS]

fig, ax = plt.subplots(figsize=(10, 6.2), dpi=150)
labels = []
for i, r in enumerate(list(young.itertuples()) + list(mature.itertuples())):
    if r.seasons < MIN_SEASONS:
        ax.scatter(r.rookie, i, color=GREY, s=60, zorder=3)
        if pd.notna(r.later):
            ax.annotate("", (r.later, i), (r.rookie, i), arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1.6))
        labels.append(f"{r.name} ({r.year}) – still developing")
    else:
        c = GREEN if r.later > r.rookie else RED
        ax.annotate("", (r.later, i), (r.rookie, i), arrowprops=dict(arrowstyle="-|>", color=c, lw=2.4, mutation_scale=16))
        ax.scatter(r.rookie, i, color="white", edgecolor=c, s=60, zorder=3, lw=2)
        right = r.later > r.rookie
        ax.text(r.later + (0.2 if right else -0.2), i, f"{r.later:+.1f}", va="center",
                ha="left" if right else "right", fontsize=8, color=c, fontweight="bold")
        labels.append(f"{r.name} ({r.year})")
    if pd.notna(r.preview):
        ax.scatter(r.preview, i, marker="*", s=170, color=PURPLE, zorder=4)
        ax.text(r.preview + 0.25, i, f"{r.preview:+.1f} preview\n2026-27, {int(r.preview_gp)} games",
                va="center", fontsize=7.5, color=PURPLE, fontstyle="italic")
ax.set_yticks(range(len(labels)), labels, fontsize=9)
ax.axvline(0, color="#333333", lw=0.9)
ax.text(0.12, len(labels) - 0.4, "above an average player →", fontsize=8, color="#555555")
ax.text(-0.12, len(labels) - 0.4, "← below average", fontsize=8, color="#555555", ha="right")
ax.set_ylim(-0.7, len(labels))
ax.set_xlim(right=max(dumb.preview.max(), dumb.later.max()) + 2.6)
ax.set_xlabel("LEBRON: estimated points added per 100 possessions vs. an average player\n"
              "(○ rookie year  →  average of later seasons   ★ current season, preview)")
ax.set_title("Did #1 overall picks get better after their rookie year?", loc="left", fontsize=13, fontweight="bold")
ax.grid(axis="x", alpha=0.3)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.tick_params(axis="y", length=0)
fig.text(0.01, 0.01, f"Green: improved. Red: declined. Grey: fewer than {MIN_SEASONS} complete seasons. "
         f"Seasons under {MIN_MINUTES} minutes skipped. The preview is partial and will change. "
         "Source: BBall Index LEBRON (bball-index.com), 2013-14 to 2026-27.", fontsize=6.3, color="#666666")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(f"{out_dir}/first-picks-evolution.svg")
fig.savefig(f"{out_dir}/first-picks-evolution.png")
print(dumb.round(2).to_string())
