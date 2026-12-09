"""Draft charts for the README.

Usage: python draft_charts.py OUT_DIR PLAYOFF_CSV[,PLAYOFF_CSV...] BOX_CSV...
Data: NocturneBear/NBA-Data-2010-2024 (MIT) for 2010-11 to 2023-24;
NBA Stats league game logs (scripts/fetch_recent_seasons.py) for 2024-25 and 2025-26.

1. Dumbbell: each #1 pick's rookie plus-minus vs. the average of later seasons.
2. Line: bottom-5 teams (best lottery odds) that reached the playoffs within
   three seasons vs. those that did not, by average win percentage.
"""
import sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

out_dir, playoff_csv, box_files = sys.argv[1], sys.argv[2], sys.argv[3:]
SOURCE = "Sources: NocturneBear/NBA-Data-2010-2024 (MIT), NBA Stats."
GREEN, RED, GREY = "#1a7f37", "#cf222e", "#9a9a9a"

box = pd.concat(pd.read_csv(f, usecols=["season_year", "gameId", "teamTricode", "personName",
                                         "minutes", "points", "plusMinusPoints"]) for f in box_files)
RENAMED = {"NOH": "NOP", "NJN": "BKN"}  # same franchise, new code
box["teamTricode"] = box.teamTricode.replace(RENAMED)

# ---------- 1. Dumbbell: rookie vs. later seasons ----------
FIRST_PICKS = {
    2010: "John Wall", 2011: "Kyrie Irving", 2012: "Anthony Davis", 2013: "Anthony Bennett",
    2014: "Andrew Wiggins", 2015: "Karl-Anthony Towns", 2016: "Ben Simmons", 2017: "Markelle Fultz",
    2018: "Deandre Ayton", 2019: "Zion Williamson", 2020: "Anthony Edwards",
    2021: "Cade Cunningham", 2022: "Paolo Banchero", 2023: "Victor Wembanyama",
    2024: "Zaccharie Risacher", 2025: "Cooper Flagg",
}
played = box[box.personName.isin(FIRST_PICKS.values()) & box.minutes.notna()
             & (box.minutes.astype(str).str.strip() != "")]
season = played.groupby(["personName", "season_year"]).agg(
    games=("plusMinusPoints", "size"), pm=("plusMinusPoints", "mean")).reset_index()
season = season[season.games >= 10]
season["season_no"] = season.groupby("personName").season_year.rank(method="dense").astype(int)
season.to_csv(f"{out_dir}/first_picks_plus_minus.csv", index=False)

rows = []
for year, name in FIRST_PICKS.items():
    d = season[season.personName == name].sort_values("season_no")
    later = d[d.season_no > 1]
    rows.append(dict(name=name, year=year, rookie=d.pm.iloc[0], later=later.pm.mean() if len(later) else None,
                     seasons=len(d)))
dumb = pd.DataFrame(rows)
mature = dumb[dumb.seasons >= 4].assign(change=lambda x: x.later - x.rookie).sort_values("change")
young = dumb[dumb.seasons < 4]

fig, ax = plt.subplots(figsize=(10, 6.4), dpi=150)
labels = []
for i, r in enumerate(list(young.itertuples()) + list(mature.itertuples())):
    is_young = r.seasons < 4
    if is_young:
        ax.scatter(r.rookie, i, color=GREY, s=60, zorder=3)
        if pd.notna(r.later):
            ax.annotate("", (r.later, i), (r.rookie, i), arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1.6))
        labels.append(f"{r.name} ({r.year}) – still developing")
        continue
    c = GREEN if r.later > r.rookie else RED
    ax.annotate("", (r.later, i), (r.rookie, i), arrowprops=dict(arrowstyle="-|>", color=c, lw=2.4, mutation_scale=16))
    ax.scatter(r.rookie, i, color="white", edgecolor=c, s=60, zorder=3, lw=2)
    ax.text(r.later + (0.25 if r.later > r.rookie else -0.25), i, f"{r.later:+.1f}", va="center",
            ha="left" if r.later > r.rookie else "right", fontsize=8, color=c, fontweight="bold")
    labels.append(f"{r.name} ({r.year})")
ax.set_yticks(range(len(labels)), labels, fontsize=9)
ax.axvline(0, color="#333333", lw=0.9)
ax.text(0.15, len(labels) - 0.4, "team better with him on court →", fontsize=8, color="#555555")
ax.text(-0.15, len(labels) - 0.4, "← team worse", fontsize=8, color="#555555", ha="right")
ax.set_ylim(-0.7, len(labels))
ax.set_xlabel("Average plus-minus per game  (○ rookie year  →  average of later seasons)")
ax.set_title("Did #1 overall picks get better after their rookie year?", loc="left", fontsize=13, fontweight="bold")
ax.grid(axis="x", alpha=0.3)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.tick_params(axis="y", length=0)
fig.text(0.01, 0.01, "Green: improved. Red: declined. Grey: fewer than 4 seasons in the data (through 2025-26). "
         "Seasons with fewer than 10 games are skipped. " + SOURCE, fontsize=6.5, color="#666666")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(f"{out_dir}/first-picks-evolution.svg")
fig.savefig(f"{out_dir}/first-picks-evolution.png")
print(dumb.round(1).to_string())

# ---------- 2. Line: bottom-5 teams, playoffs within 3 seasons or not ----------
team_pts = box.groupby(["season_year", "gameId", "teamTricode"]).points.sum().reset_index()
opp = team_pts.rename(columns={"teamTricode": "opp", "points": "opp_points"})
games = team_pts.merge(opp, on=["season_year", "gameId"])
games = games[games.teamTricode != games.opp]
games["win"] = games.points > games.opp_points
rec = games.groupby(["season_year", "teamTricode"]).win.mean().reset_index(name="win_pct")
seasons = sorted(rec.season_year.unique())
idx = {s: i for i, s in enumerate(seasons)}
rec["s"] = rec.season_year.map(idx)

po = pd.concat(pd.read_csv(f, usecols=["season_year", "gameId", "teamTricode"]) for f in playoff_csv.split(","))
po = po[po.gameId.astype(str).str.lstrip("0").str.startswith("4")]  # playoff round only, no play-in
po["teamTricode"] = po.teamTricode.replace(RENAMED)
po = po[["season_year", "teamTricode"]].drop_duplicates()
po["s"] = po.season_year.map(idx)
po_seasons = set(po.season_year)
playoff = set(zip(po.teamTricode, po.s))

traj = []
for s in range(len(seasons) - 3):
    if not all(seasons[s + k] in po_seasons for k in (1, 2, 3)):
        continue  # cannot judge without playoff data for the next 3 seasons
    worst = rec[rec.s == s].nsmallest(5, "win_pct")
    for t in worst.teamTricode:
        made = any((t, s + k) in playoff for k in (1, 2, 3))
        for k in range(4):
            w = rec[(rec.teamTricode == t) & (rec.s == s + k)].win_pct
            if len(w):
                traj.append(dict(start=seasons[s], team=t, k=k, win_pct=w.iloc[0], made=made))
traj = pd.DataFrame(traj)
traj.to_csv(f"{out_dir}/bottom5_trajectories.csv", index=False)
avg = traj.groupby(["made", "k"]).win_pct.mean().unstack(0) * 100
n = traj[traj.k == 0].groupby("made").size()

fig, ax = plt.subplots(figsize=(10, 5.6), dpi=150)
for made, c, label in [(True, GREEN, "Reached the playoffs within 3 seasons"),
                       (False, RED, "Missed the playoffs all 3 seasons")]:
    ax.plot(avg.index, avg[made], marker="o", lw=3, color=c, label=f"{label} ({n[made]} cases)")
    for k, v in avg[made].items():
        ax.annotate(f"{v:.0f}%", (k, v), xytext=(0, 9 if made else -16), textcoords="offset points", ha="center",
                    fontsize=9, color=c, fontweight="bold")
ax.axhline(50, color="#333333", lw=0.8, ls="--")
ax.text(-0.1, 51, "50% = as many wins as losses", fontsize=8, color="#555555")
ax.set_xticks(range(4), ["Bottom-5 season\n(best lottery odds)", "+1 season", "+2 seasons", "+3 seasons"])
ax.set_ylabel("Average win percentage")
ax.set_ylim(0, 65)
ax.set_title("Bottom-5 teams: who turned a high pick into a playoff team?", loc="left", fontsize=13, fontweight="bold")
ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 0.93))
ax.grid(axis="y", alpha=0.3)
ax.spines[["top", "right"]].set_visible(False)
fig.text(0.01, 0.01, "Each case: one of the five worst records in a season, followed for three seasons. "
         "Play-in games do not count as playoffs. " + SOURCE,
         fontsize=6.5, color="#666666")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(f"{out_dir}/bottom5-playoffs.svg")
fig.savefig(f"{out_dir}/bottom5-playoffs.png")
print(avg.round(1)); print(n); print("start seasons:", sorted(traj.start.unique()))
