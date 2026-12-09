"""#1 picks drafted 2015-2023: rookie year -> now (average of the two most recent seasons).

Usage: python arrow_chart.py LEBRON_CSV DARKO_CSV OUT_DIR BOX_CSV...
- Season value = mean of LEBRON and DARKO + a 3-point bonus (each three above the league rate counts 3.5 points).
- A season counts only with 250+ regular-season minutes. The 2026-27 season in progress counts as a preview
  under the same rule, so players with few games this season fall back to their last two completed seasons.
"""

import sys

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

leb_csv, dar_csv, out_dir, box_files = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
GREEN, RED, PURPLE, AMBER, GREY = "#1a7f37", "#cf222e", "#8250df", "#9a6700", "#57606a"
MIN_MINUTES, THREE_BONUS, PREVIEW = 250, 0.5, "2026-27"
DRAFT_YEAR = {
    "Karl-Anthony Towns": 2015,
    "Ben Simmons": 2016,
    "Markelle Fultz": 2017,
    "Deandre Ayton": 2018,
    "Zion Williamson": 2019,
    "Anthony Edwards": 2020,
    "Cade Cunningham": 2021,
    "Paolo Banchero": 2022,
    "Victor Wembanyama": 2023,
}
NOTES = {"Ben Simmons": "missed his first season; rookie year = 2017-18"}


def to_minutes(v):
    s = str(v).strip()
    if s in ("", "nan", "None"):
        return 0.0
    if ":" in s:
        m, sec = s.split(":")[:2]
        return float(m) + float(sec) / 60
    return float(s)


box = pd.concat(
    pd.read_csv(f, usecols=["season_year", "personName", "minutes", "threePointersMade"])
    for f in box_files
)
box["min"] = box.minutes.map(to_minutes)
box["fg3"] = pd.to_numeric(box.threePointersMade, errors="coerce").fillna(0)
league = box.groupby("season_year").fg3.sum() / box.groupby("season_year")["min"].sum()
pl = (
    box[box.personName.isin(DRAFT_YEAR)]
    .groupby(["personName", "season_year"])[["min", "fg3"]]
    .sum()
    .reset_index()
)
pl["bonus"] = THREE_BONUS * (pl.fg3 / pl["min"] - pl.season_year.map(league)) * 48
pl = pl.rename(columns={"personName": "player_name", "season_year": "season"})

leb = pd.read_csv(leb_csv).rename(columns={"lebron": "total", "o_lebron": "off", "d_lebron": "dfn"})
dar = pd.read_csv(dar_csv).rename(columns={"dpm": "total", "o_dpm": "off", "d_dpm": "dfn"})
leb["src"], dar["src"] = "LEBRON", "DARKO"
cols = ["season", "player_name", "total", "off", "dfn", "src"]
both = pd.concat([leb[cols], dar[cols]])
both = both[both.player_name.isin(DRAFT_YEAR)]
season = (
    both.groupby(["player_name", "season"])
    .agg(total=("total", "mean"), off=("off", "mean"), dfn=("dfn", "mean"))
    .reset_index()
)
gap = both.pivot_table(index=["player_name", "season"], columns="src", values="total").reset_index()
season = season.merge(gap, on=["player_name", "season"]).merge(pl, on=["player_name", "season"])
season = season[season["min"] >= MIN_MINUTES].sort_values("season")
season["base"] = season.total
season["total"] = season.base + season.bonus
season["off"] = season.off + season.bonus  # shooting is offense
season["preview"] = season.season == PREVIEW
season.round(2).to_csv(f"{out_dir}/first_picks_2015_2023.csv", index=False)

rows = []
for name, year in DRAFT_YEAR.items():
    d = season[season.player_name == name]
    now = d.iloc[-2:]
    played_now = box[(box.personName == name) & (box.season_year == PREVIEW)]
    note = NOTES.get(name, "")
    if not now.preview.any():
        g = len(played_now)
        note = (note + "; " if note else "") + (
            f"2026-27 not counted: {g} games so far" if g else "not playing in 2026-27"
        )
    lgap = now.LEBRON.mean() - now.DARKO.mean()
    if abs(lgap) >= 2:
        note = (
            note + "; " if note else ""
        ) + f"metrics disagree: LEBRON {now.LEBRON.mean():+.1f}, DARKO {now.DARKO.mean():+.1f}"
    rows.append(
        {
            "name": name,
            "year": year,
            "rookie": d.total.iloc[0],
            "rookie_season": d.season.iloc[0],
            "now": now.total.mean(),
            "off": now.off.mean(),
            "dfn": now.dfn.mean(),
            "seasons": " + ".join(now.season),
            "has_preview": now.preview.any(),
            "preview": d[d.preview].total.mean() if now.preview.any() else None,
            "note": note,
        }
    )
t = pd.DataFrame(rows).sort_values("now").reset_index(drop=True)

fig, ax = plt.subplots(figsize=(16, 8.4), dpi=150)
for i, r in t.iterrows():
    c = GREEN if (r.now > 0 and r.now > r.rookie) else RED
    # dumbbell: hollow = rookie year, filled = now; a plain line reads even when the change is tiny
    ax.plot([r.rookie, r.now], [i, i], color=c, lw=3, solid_capstyle="round", zorder=2)
    ax.scatter(r.rookie, i, color="white", edgecolor=c, s=110, zorder=3, lw=2.2)
    ax.scatter(r.now, i, color=c, s=110, zorder=4)
    for x, v, bold in [
        (9.6, r.now, True),
        (11.4, r.now - r.rookie, True),
        (12.9, r.off, False),
        (14.4, r.dfn, False),
    ]:
        ax.text(
            x,
            i,
            f"{v:+.1f}",
            va="center",
            ha="right",
            fontsize=10.5,
            color=(GREEN if v > 0 else RED) if bold else "#333333",
            fontweight="bold" if bold else "normal",
        )
    ax.text(14.9, i, r.seasons.replace(" + ", ", "), va="center", fontsize=8, color=GREY)
n = len(t)
ax.set_yticks(range(n), [f"{r.name} ({r.year})" for r in t.itertuples()], fontsize=11)
ax.axvline(0, color="#333333", lw=0.9)
ax.axvspan(8.6, 17.4, color="#f6f8fa", zorder=0)
for x, h, ha in [
    (9.6, "Now", "right"),
    (11.4, "vs rookie", "right"),
    (12.9, "Off", "right"),
    (14.4, "Def", "right"),
    (14.9, "Seasons in 'Now'", "left"),
]:
    ax.text(x, n - 0.3, h, fontsize=8, fontweight="bold", ha=ha)
ax.text(0.1, n - 0.3, "above average →", fontsize=8, color=GREY)
ax.text(-0.1, n - 0.3, "← below average", fontsize=8, color=GREY, ha="right")
ax.set_xlim(-5, 17.4)
ax.set_ylim(-0.7, n + 0.1)
ax.set_xticks(range(-4, 9, 2))
ax.set_xlabel(
    "Points added per 100 possessions vs. an average player: mean of LEBRON and DARKO + 3-point bonus\n"
    "○ rookie year   ● now (average of the two most recent seasons, 2026-27 included as a preview)"
)
ax.set_title(
    "#1 picks drafted 2015-2023: rookie year vs. now", loc="left", fontsize=15, fontweight="bold"
)
ax.grid(axis="x", alpha=0.3)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.tick_params(axis="y", length=0)
fig.text(
    0.01,
    0.012,
    "Green: improved and above average now. Red: declined, or still below average. Seasons under "
    f"{MIN_MINUTES} minutes skipped. 3-point bonus: each three above the league rate counts 3.5 points.\n"
    "2026-27 is a season in progress (preview) and will change. Sources: BBall Index LEBRON, DARKO DPM "
    "(darko.app), NBA box scores. As of Dec 9, 2026.",
    fontsize=8,
    color="#666666",
)
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(f"{out_dir}/first-picks-evolution.svg")
fig.savefig(f"{out_dir}/first-picks-evolution.png")
print(t.drop(columns=["note"]).round(2).to_string())
print(t[["name", "note"]].to_string())
