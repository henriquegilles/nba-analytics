"""Fetch end-of-season DARKO DPM (total, offense, defense) for the #1 picks via DARKO's public MCP endpoint.

Usage: python darko_fetch.py OUT_CSV
"""

import csv
import json
import sys
import time
import urllib.request

URL = "https://www.darko.app/mcp"
HDR = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
IDS = {
    202322: "John Wall",
    202681: "Kyrie Irving",
    203076: "Anthony Davis",
    203461: "Anthony Bennett",
    203952: "Andrew Wiggins",
    1626157: "Karl-Anthony Towns",
    1627732: "Ben Simmons",
    1628365: "Markelle Fultz",
    1629028: "Deandre Ayton",
    1629627: "Zion Williamson",
    1630162: "Anthony Edwards",
    1630595: "Cade Cunningham",
    1631094: "Paolo Banchero",
    1641705: "Victor Wembanyama",
    1642258: "Zaccharie Risacher",
    1642843: "Cooper Flagg",
}
sid = None


def call(method, params=None, i=1):
    global sid
    body = {"jsonrpc": "2.0", "method": method}
    if i:
        body["id"] = i
    if params:
        body["params"] = params
    h = dict(HDR, **({"Mcp-Session-Id": sid} if sid else {}))
    r = urllib.request.urlopen(
        urllib.request.Request(URL, json.dumps(body).encode(), h), timeout=60
    )
    sid = r.headers.get("Mcp-Session-Id") or sid
    txt = r.read().decode()
    for line in txt.splitlines():
        if line.startswith("data:"):
            return json.loads(line[5:])
    return json.loads(txt) if txt.strip() else None


call(
    "initialize",
    {
        "protocolVersion": "2025-03-26",
        "capabilities": {},
        "clientInfo": {"name": "portfolio-chart", "version": "1"},
    },
)
call("notifications/initialized", i=None)

values = {}
ids = list(IDS)
for metric in ["dpm", "o_dpm", "d_dpm"]:
    for k in range(0, len(ids), 6):
        res = call(
            "tools/call",
            {
                "name": "get_player_histories",
                "arguments": {"ids": ids[k : k + 6], "metric": metric},
            },
            3,
        )
        data = res["result"].get("structuredContent") or json.loads(
            res["result"]["content"][0]["text"]
        )
        for p in data["players"]:
            for per in p["periods"]:
                y = int(per["period"])
                key = (IDS[p["nba_id"]], f"{y - 1}-{str(y)[2:]}")
                values.setdefault(key, {})[metric] = round(per["end"]["value"], 2)
                values[key]["end_date"] = per["end"]["date"]
        time.sleep(1)

with open(sys.argv[1], "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["season", "player_name", "dpm", "o_dpm", "d_dpm", "end_date"])
    for (name, season), v in sorted(values.items(), key=lambda x: (x[0][1], x[0][0])):
        w.writerow([season, name, v.get("dpm"), v.get("o_dpm"), v.get("d_dpm"), v["end_date"]])
print(len(values), "player-seasons")
