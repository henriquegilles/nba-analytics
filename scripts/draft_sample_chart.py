"""Top five career Win Shares in the demo draft sample (ci/sample_seeds/draft.csv).

Usage: python draft_sample_chart.py ci/sample_seeds/draft.csv docs
"""

import sys

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

csv, out_dir = sys.argv[1], sys.argv[2]
d = pd.read_csv(csv).dropna(subset=["win_shares"])
top = d.nlargest(5, "win_shares").iloc[::-1]
labels = [f"{r.player_name}  ·  {r.draft_year} pick #{int(r.pick)}" for r in top.itertuples()]

fig, ax = plt.subplots(figsize=(10, 4.2), dpi=150)
colors = ["#1a7f37" if p == 1 else "#8c959f" for p in top.pick]
ax.barh(labels, top.win_shares, color=colors, height=0.6)
for i, v in enumerate(top.win_shares):
    ax.text(v + 2, i, f"{v:.1f}", va="center", fontsize=10, fontweight="bold")
ax.set_xlim(0, top.win_shares.max() * 1.12)
ax.set_xlabel("Career Win Shares (Basketball Reference)")
fig.suptitle(
    "Most career Win Shares in the demo sample: 1987 draft and first 39 picks of 1988",
    x=0.01,
    ha="left",
    fontsize=12,
    fontweight="bold",
)
ax.spines[["top", "right"]].set_visible(False)
ax.tick_params(axis="y", length=0, labelsize=10)
ax.grid(axis="x", alpha=0.3)
fig.text(
    0.01,
    0.01,
    "Green: #1 overall pick. Players who never played in the NBA have no Win Shares and are left out.",
    fontsize=7.5,
    color="#666666",
)
fig.tight_layout(rect=(0, 0.04, 1, 0.95))
fig.savefig(f"{out_dir}/draft-sample.svg")
fig.savefig(f"{out_dir}/draft-sample.png")
print(top[["draft_year", "pick", "player_name", "win_shares"]].to_string())
