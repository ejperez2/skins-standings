"""One-off (2026-12-31): make every past day in standings_history.csv the last run before that day's first tip-off.

Until then each day kept its last run, often partway through the night's games. Each earlier run is in git history.
- A cell is replaced only if it still equals that day's last published run. Cells recalculated later (odds and ranges
  through Nov 6, Best guess odds through Nov 15, Kalshi odds through Dec 29, the Dec 13-14 Vegas lines) are kept: the
  odds were computed from the morning's team_projection_history.csv snapshot, so they are already pre-game.
- A run missing a source the day later had is passed over for an earlier complete one (Dec 5: CBS). If no pre-game
  run had it (a source added that evening), the day's saved value is kept.
- If the model changed after tip-off (Nov 7, Nov 25), odds and ranges come from the day's first run of the new model.
- Source avg is recomputed from the row's sources.
- bpi_history.csv and market_history.csv (Bulls & Mavs charts) get the same treatment. Nothing in them was recalculated
  later, so each day simply takes its last pre-game copy; a measure first saved after tip-off that day is kept.
Needs full git history (git fetch --unshallow). Usage: python3 analysis/pregame_history.py [--write]
"""
import csv, io, json, subprocess, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from statistics import mean
from zoneinfo import ZoneInfo

F = "standings_history.csv"
FIRST, LAST = "2026-10-20", "2026-12-30"
SRC = ["vegas_consensus", "team_rankings", "espn_bpi", "cbs_sports", "basketball_reference", "opta", "darko", "dnt",
       "crafted", "bayes", "kalshi"]
git = lambda *a: subprocess.check_output(["git", *a], text=True)


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def same(a, b):
    x, y = num(a), num(b)
    return (a or "NA") == (b or "NA") if x is None or y is None else abs(x - y) < 1e-6


def is_odds(k):
    return k.startswith(("win_prob", "range_", "model_"))


def tipoffs():
    def month(m):
        u = f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={m}&limit=500"
        return json.load(urllib.request.urlopen(u, timeout=60))["events"]
    tip = {}
    with ThreadPoolExecutor() as ex:
        for e in (e for evs in ex.map(month, ("202610", "202611", "202612")) for e in evs):
            status = e["competitions"][0]["status"]["type"]["name"]
            if e["season"]["type"] != 2 or status in ("STATUS_POSTPONED", "STATUS_CANCELED"):
                continue
            t = datetime.strptime(e["date"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
            d = t.astimezone(ZoneInfo("America/New_York")).date().isoformat()
            tip[d] = min(t, tip.get(d, t))
    return tip


def simple(f, keys, whole):
    """Swap each past day's rows for their last pre-game copy, token by token so the file's quoting is untouched.
    whole: take the row as it was, blanks included (a market with no bid); otherwise a blank keeps the saved value."""
    def split(text):
        head, *body = [line.split(",") for line in text.splitlines()]
        return [h.strip('"') for h in head], body
    head, body = split(open(f, newline="").read())
    ix = [head.index(k) for k in keys]
    pre = {}
    for line in git("log", "--reverse", "--format=%H %cI", "--", f).splitlines():
        h, c = line.split()
        c = datetime.fromisoformat(c)
        d = c.astimezone(ZoneInfo("America/Chicago")).date().isoformat()
        if d <= LAST and d in tip and c < tip[d]:
            hd, b = split(git("show", f"{h}:{f}"))
            pre[d] = {tuple(r[hd.index(k)].strip('"') for k in keys): dict(zip(hd, r))
                      for r in b if r[hd.index("date")].strip('"') == d}
    days, n = set(), 0
    for r in body:
        key = tuple(r[i].strip('"') for i in ix)
        if key[0] not in pre:
            continue
        if key not in pre[key[0]]:
            print("  no pre-game copy, kept:", *key)
            continue
        for i, k in enumerate(head):
            new = pre[key[0]][key].get(k)
            if i not in ix and new is not None and (whole or new not in ("", "NA")) and new != r[i]:
                r[i] = new
                n += 1
                days.add(key[0])
    print(f"{f}: {n} values on {len(days)} days changed, of {len({r[ix[0]] for r in body})} days")
    if "--write" in sys.argv:
        head = [f'"{h}"' for h in head]
        open(f, "w", newline="").write("\n".join(",".join(r) for r in [head] + body) + "\n")


def versions():
    """Every published copy of each day's rows, committed on that (Chicago) day: {day: [(time, {player: row})]}"""
    out = {}
    for line in git("log", "--reverse", "--format=%H %cI", "--since=2026-10-15", "--", F).splitlines():
        h, c = line.split()
        c = datetime.fromisoformat(c)
        d = c.astimezone(ZoneInfo("America/Chicago")).date().isoformat()
        rows = {r["player"]: r for r in csv.DictReader(io.StringIO(git("show", f"{h}:{F}"))) if r["date"] == d}
        if rows:
            out.setdefault(d, []).append((c, rows))
    return out


text = open(F, newline="").read()
rows = list(csv.DictReader(io.StringIO(text)))
cols = list(rows[0])


def dump(rows):   # same layout as R's write.csv(row.names = FALSE)
    q = lambda k, v: v if v == "NA" or k not in ("player", "model_version") else f'"{v}"'
    return "\n".join([",".join(f'"{c}"' for c in cols)] + [",".join(q(k, r[k]) for k in cols) for r in rows]) + "\n"


assert dump(rows) == text, "file layout changed: writing it back would touch every line"

tip, vers, changed = tipoffs(), versions(), []
for r in rows:
    d, p = r["date"], r["player"]
    if not FIRST <= d <= LAST or d not in tip:
        continue
    pre = [v for c, v in vers[d] if c < tip[d]]
    last = vers[d][-1][1][p]
    if not pre or pre[-1] is vers[d][-1][1]:
        continue
    full = [v for v in pre if all(num(v[p].get(k)) is not None for k in SRC if num(last.get(k)) is not None)]
    pick = (full or pre)[-1][p]
    odds = pick
    if pick.get("model_version") != r["model_version"]:
        odds = next((v[p] for _, v in vers[d] if v[p].get("model_version") == r["model_version"]), r)
    old = dict(r)
    for k in cols:
        new = (odds if is_odds(k) else pick).get(k)
        if k in last and same(r[k], last[k]) and new not in (None, "", "NA"):
            r[k] = new
    listed = lambda x, skip: [num(x[k]) for k in SRC if k not in skip and num(x[k]) is not None]
    for skip in ((), ("kalshi",)):   # Kalshi's earlier days were filled in without changing Source avg
        if abs(mean(listed(old, skip)) - num(old["projection_average"])) < 1e-3:
            r["projection_average"] = f"{mean(listed(r, skip)):.15g}"
            break
    else:
        raise SystemExit(f"{d} {p}: Source avg does not match its sources")
    if r != old:
        changed.append((old, r))

for o, n in changed:
    if o["player"] == "Eristeo":
        s = lambda x: f"{x['actual_skins']:>3} {num(x['weighted_average']):6.1f} avg {num(x['projection_average']):6.1f} best {num(x['win_prob_best']) or 0:.3f}"
        print(n["date"], s(o), "->", s(n))
print(F + ":", len(changed), "rows changed")
simple("bpi_history.csv", ("date", "team"), whole=False)
simple("market_history.csv", ("date", "source", "market", "team", "line"), whole=True)
if "--write" in sys.argv:
    open(F, "w", newline="").write(dump(rows))
