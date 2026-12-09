"""#1 picks: rookie year vs. the last two seasons, using a consensus of LEBRON and DARKO.

Usage: python consensus_chart.py LEBRON_CSV DARKO_CSV OUT_DIR BOX_CSV...
- LEBRON (BBall Index) covers 2013-14 onward; DARKO DPM covers 1996-97 onward.
- A season's value is the mean of the metrics available for it.
- A season counts only if the player logged 250+ regular-season minutes (from the box scores).
- Rows marked preview (the 2026-27 season in progress) are shown separately and never averaged.
"""
import sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

lebron_csv, darko_csv, out_dir, box_files = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
GREEN, RED, GREY, PURPLE, AMBER = "#1a7f37", "#cf222e", "#9a9a9a", "#8250df", "#9a6700"
MIN_MINUTES, MIN_SEASONS, PREVIEW = 250, 3, "2026-27"
DRAFT_YEAR = {"John Wall": 2010, "Kyrie Irving": 2011, "Anthony Davis": 2012, "Anthony Bennett": 2013,
              "Andrew Wiggins": 2014, "Karl-Anthony Towns": 2015, "Ben Simmons": 2016, "Markelle Fultz": 2017,
              "Deandre Ayton": 2018, "Zion Williamson": 2019, "Anthony Edwards": 2020, "Cade Cunningham": 2021,
              "Paolo Banchero": 2022, "Victor Wembanyama": 2023, "Zaccharie Risacher": 2024, "Cooper Flagg": 2025}
NOTES = {"Ben Simmons": "missed his first season; rookie year = 2017-18",
         "Anthony Bennett": "out of the NBA after 2016-17",
         "John Wall": "DARKO only", "Kyrie Irving": "DARKO only", "Anthony Davis": "DARKO only"}


def to_minutes(v):
    s = str(v).strip()
    if s in ("", "nan", "None"):
        return 0.0
    if ":" in s:
        m, sec = s.split(":")[:2]
        return float(m) + float(sec) / 60
    return float(s)


# minutes played per player-season (regular season)
box = pd.concat(pd.read_csv(f, usecols=["season_year", "personName", "minutes"]) for f in box_files)
box = box[box.personName.isin(DRAFT_YEAR)]
box["min"] = box.minutes.map(to_minutes)
played = box.groupby(["personName", "season_year"])["min"].sum().reset_index()
played = played[played["min"] >= MIN_MINUTES].rename(columns={"personName": "player_name", "season_year": "season"})

leb = pd.read_csv(lebron_csv).rename(columns={"lebron": "total", "o_lebron": "off", "d_lebron": "def"})
leb["source"] = "LEBRON"
dar = pd.read_csv(darko_csv).rename(columns={"dpm": "total", "o_dpm": "off", "d_dpm": "def"})
dar["source"] = "DARKO"
dar["preview"] = dar.season == PREVIEW
both = pd.concat([leb[["season", "player_name", "total", "off", "def", "source", "preview"]],
                  dar[["season", "player_name", "total", "off", "def", "source", "preview"]]])

done = both[~both.preview].merge(played[["player_name", "season"]], on=["player_name", "season"])
per_season = done.groupby(["player_name", "season"]).agg(
    total=("total", "mean"), off=("off", "mean"), dfn=("def", "mean"), sources=("source", "nunique")).reset_index()
wide = done.pivot_table(index=["player_name", "season"], columns="source", values="total").reset_index()
per_season = per_season.merge(wide, on=["player_name", "season"], how="left")
per_season.round(2).to_csv(f"{out_dir}/first_picks_consensus.csv", index=False)
preview_names = set(leb[leb.preview].player_name)  # the current-season preview is shown for players LEBRON also rates
prev = both[both.preview & both.player_name.isin(preview_names)].groupby("player_name").total.mean()

rows = []
for name, year in DRAFT_YEAR.items():
    d = per_season[per_season.player_name == name].sort_values("season")
    if d.empty:
        continue
    last2 = d.iloc[-2:] if len(d) >= 3 else d.iloc[1:]
    rows.append(dict(name=name, year=year, seasons=len(d), rookie=d.total.iloc[0],
                     now=last2.total.mean() if len(last2) else None,
                     off=last2.off.mean() if len(last2) else None, dfn=last2.dfn.mean() if len(last2) else None,
                     lebron=last2.get("LEBRON").mean() if len(last2) else None,
                     darko=last2.get("DARKO").mean() if len(last2) else None,
                     last=", ".join(last2.season), preview=prev.get(name)))
t = pd.DataFrame(rows)
t["gap"] = (t.lebron - t.darko).abs()
mature = t[t.seasons >= MIN_SEASONS].sort_values("now")
young = t[t.seasons < MIN_SEASONS]
order = list(young.itertuples()) + list(mature.itertuples())

fig, ax = plt.subplots(figsize=(13, 7.6), dpi=150)
labels = []
for i, r in enumerate(order):
    if r.seasons < MIN_SEASONS:
        ax.scatter(r.rookie, i, color=GREY, s=55, zorder=3)
        if pd.notna(r.now):
            ax.annotate("", (r.now, i), (r.rookie, i), arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1.5))
        labels.append(f"{r.name} ({r.year}) – still developing")
    else:
        c = GREEN if (r.now > 0 and r.now > r.rookie) else RED
        ax.annotate("", (r.now, i), (r.rookie, i), arrowprops=dict(arrowstyle="-|>", color=c, lw=2.4, mutation_scale=15))
        ax.scatter(r.rookie, i, color="white", edgecolor=c, s=55, zorder=3, lw=2)
        labels.append(f"{r.name} ({r.year})")
    if pd.notna(r.now):
        col = GREY if r.seasons < MIN_SEASONS else (GREEN if (r.now > 0 and r.now > r.rookie) else RED)
        for x, v, bold in [(9.6, r.now, True), (11.4, r.now - r.rookie, True), (12.9, r.off, False), (14.4, r.dfn, False)]:
            vc = GREY if r.seasons < MIN_SEASONS else ((GREEN if v > 0 else RED) if bold else "#333333")
            ax.text(x, i, f"{v:+.1f}", va="center", ha="right", fontsize=8.5,
                    color=vc, fontweight="bold" if bold else "normal")
    flag = []
    if pd.notna(r.gap) and r.gap >= 2:
        flag.append(f"metrics disagree: LEBRON {r.lebron:+.1f}, DARKO {r.darko:+.1f}")
    if r.name in NOTES:
        flag.append(NOTES[r.name])
    if flag:
        ax.text(-5.4, i - 0.36, "; ".join(flag), fontsize=6.5, color=AMBER, fontstyle="italic")
    if pd.notna(r.preview):
        ax.scatter(r.preview, i, marker="*", s=160, color=PURPLE, zorder=4)
        ax.text(r.preview + 0.15, i + 0.3, f"{r.preview:+.1f} preview", fontsize=7, color=PURPLE, fontstyle="italic")

n = len(labels)
ax.set_yticks(range(n), labels, fontsize=9)
ax.axvline(0, color="#333333", lw=0.9)
ax.axvspan(8.6, 14.8, color="#f6f8fa", zorder=0)
for x, h in [(9.6, "Now"), (11.4, "vs rookie"), (12.9, "Off"), (14.4, "Def")]:
    ax.text(x, n - 0.2, h, fontsize=8, fontweight="bold", ha="right")
ax.text(0.1, n - 0.2, "above average →", fontsize=8, color="#555555")
ax.text(-0.1, n - 0.2, "← below average", fontsize=8, color="#555555", ha="right")
ax.set_xlim(-5.5, 14.8)
ax.set_ylim(-0.7, n + 0.2)
ax.set_xticks(range(-4, 9, 2))
ax.set_xlabel("Points added per 100 possessions vs. an average player (mean of LEBRON and DARKO)\n"
              "○ rookie year  →  average of the last two seasons    ★ 2026-27 so far, preview")
ax.set_title("Where are the #1 picks now, compared with their rookie year?", loc="left", fontsize=13, fontweight="bold")
ax.grid(axis="x", alpha=0.3)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.tick_params(axis="y", length=0)
fig.text(0.01, 0.01, f"Green: improved and above average now. Red: declined, or still below average. Grey: fewer than {MIN_SEASONS} seasons. Now = average of the last two seasons.\n"
         f"Seasons under {MIN_MINUTES} minutes skipped. Preview = season in progress, will change. "
         "Sources: BBall Index LEBRON (2013-14 on), DARKO DPM end-of-season ratings (darko.app). As of Dec 9, 2026.",
         fontsize=6.3, color="#666666")
fig.tight_layout(rect=(0, 0.045, 1, 1))
fig.savefig(f"{out_dir}/first-picks-evolution.svg")
fig.savefig(f"{out_dir}/first-picks-evolution.png")
print(t.round(2).to_string())
