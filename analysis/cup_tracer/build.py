# Which projection sources took in the NBA Cup final (Dec 11, 2026, BOS 94 - SAS 84)?
#
# The final is a real game that does not count toward the standings, so no source's W-L changes. A source can only
# react to it through its team ratings, and only if its data feed includes the game. That makes the game a tracer:
# it shows which sources read an "all games" feed and which read regular-season results only.
#
# Test, per source, on the morning snapshots (team_projection_history.csv, first run after 5 AM CT):
#   contrast   = change in BOS projected wins minus change in SAS (cancels anything that moves every team)
#   expected   = what the contrast would be if the source treated the final like a regular-season game, minus the
#                banked win/loss: its rating-only slope (the move per unit of surprise, won - pregame win prob, left
#                after removing the result itself, from every single-game team-night) x the final's surprise for
#                both teams (BOS won at 43.8%, SAS lost at 56.2%: 0.562 + 0.562)
#   null       = the same contrast for every pair of teams that were idle over another no-game window (Nov 3, Nov 26,
#                Dec 9; for longer windows, every window of that length) and on the night before it (BOS and SAS were: neither played Dec 10), never including the final. It carries each
#                source's own day-to-day noise and rounding, without catch-up on games the source had not absorbed yet
#   weight     = contrast / expected: 1 = treated like a regular game, 0 = ignored; with a 90% range from the null
#   llr        = log likelihood ratio, took it in (normal around expected) vs ignored it (normal around 0)
#   frozen %   = share of past windows in which the source changed no team at all: a source that often skips days
#                cannot be read from a zero
#
# Run from the repo root:  python3 analysis/cup_tracer/build.py [START END]
#   default window 2026-12-11 -> 2026-12-12. A longer window (e.g. 2026-12-11 2026-12-13) catches slow sources,
#   as long as neither BOS nor SAS has played in between (the script checks).
# Pregame odds come from the Daily Matchups history (MATCHUPS_DIR, a local skins_history folder, or GitHub).
import os, sys, glob, io, urllib.request, warnings
import pandas as pd, numpy as np
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
S = ['tr', 'espn', 'crafted', 'vegas', 'dnt', 'opta', 'darko', 'br', 'cbs']
NM = {'tr': 'TeamRankings', 'espn': 'ESPN BPI', 'crafted': 'Crafted', 'vegas': 'Vegas', 'dnt': 'DNT', 'opta': 'Opta',
      'darko': 'DARKO', 'br': 'Bball-Ref', 'cbs': 'CBS'}
CUP_ID, A, B = '2026-12-11_1', 'Boston Celtics', 'San Antonio Spurs'
START, END = (sys.argv[1], sys.argv[2]) if len(sys.argv) == 3 else ('2026-12-11', '2026-12-12')

tp = pd.read_csv('team_projection_history.csv'); tp['g'] = tp.wins + tp.losses
dates = sorted(d for d in tp.date.unique() if d >= '2026-10-27')
snap = {d: tp[tp.date == d].set_index('team') for d in dates}
k = dates.index(END) - dates.index(START)
assert k >= 1 and (snap[END].g - snap[START].g)[[A, B]].eq(0).all(), 'BOS or SAS played inside the window'

# Daily Matchups results with pregame odds (the final itself is left out of the slopes)
mdir = os.environ.get('MATCHUPS_DIR')
if mdir:
    sk = pd.concat([pd.read_csv(f) for f in glob.glob(os.path.join(mdir, '2026-*.csv'))])
else:
    raw = 'https://raw.githubusercontent.com/ejperez2/Daily-Skins-Matchups/main/skins_history/'
    parts = []
    for d in dates:
        try: parts.append(pd.read_csv(io.StringIO(urllib.request.urlopen(raw + d + '.csv').read().decode())))
        except Exception: pass
    sk = pd.concat(parts)
cup = sk[sk.game_id == CUP_ID].set_index('Team')
cup_p = {t: (r.Expected_Skins if r.Pick == 'W' else 1 - r.Expected_Skins) for t, r in cup.iterrows()}
cup_won = {t: float(str(r.Won_Game).upper() == 'TRUE') for t, r in cup.iterrows()}
surprise = (cup_won[A] - cup_p[A]) - (cup_won[B] - cup_p[B])
sk = sk[sk.Won_Game.notna() & (sk.game_id != CUP_ID)].copy()
sk['p'] = np.where(sk.Pick == 'W', sk.Expected_Skins, 1 - sk.Expected_Skins)
sk['won'] = sk.Won_Game.astype(str).str.upper().eq('TRUE').astype(float)
skd = {d: g.set_index('Team') for d, g in sk.groupby('Date')}

def played(a, b): return snap[b].g - snap[a].g

rows = []
for s in S:
    # rating-only slope at lags 1 and 2 (slow sources need two mornings); the larger one is the expectation
    slopes = []
    for lag in (1, 2):
        xs, ys = [], []
        for i, a in enumerate(dates[:-lag]):
            if a not in skd: continue
            g1, g2 = played(a, dates[i + 1]), played(a, dates[i + lag])
            d = snap[dates[i + lag]][s] - snap[a][s]
            for t, r in skd[a].groupby(level=0).first().iterrows():
                if g1.get(t, 0) == 1 and g2.get(t, 0) == 1 and pd.notna(d.get(t)):
                    xs.append(r.won - r.p); ys.append(d[t] - (r.won - r.p))
        slopes.append(np.polyfit(xs, ys, 1)[0])
    # null: contrasts between teams idle over other k-morning windows (and the night before). Like for like: windows
    # with no regular-season games at all (the final's window had none), since on game nights opponent-adjusted
    # ratings move idle teams too. Longer windows always hold games, so they fall back to every window.
    # frozen: share of all windows in which the source changed no team at all
    quiet, every, frozen = [], [], []
    for i in range(len(dates) - k):
        a, b = dates[i], dates[i + k]
        if a <= START < b or i == 0: continue
        d = (snap[b][s] - snap[a][s]).dropna()
        if len(d) < 30: continue
        frozen.append(d.abs().max() == 0)
        idle = d[played(dates[i - 1], b).reindex(d.index).eq(0)].values
        pairs = [x - y for i_, x in enumerate(idle) for j_, y in enumerate(idle) if i_ != j_]
        every += pairs
        if played(a, b).sum() == 0: quiet += pairs
    null, null_kind = (quiet, 'no-game windows') if quiet else (every, 'all windows')
    null = np.array(null); sd = max(null.std(), 0.07)    # 0.07 floor: sources that round to 0.1 per team
    dA, dB = snap[END][s][A] - snap[START][s][A], snap[END][s][B] - snap[START][s][B]
    c, ce = dA - dB, max(slopes) * surprise
    changed = (snap[END][s] - snap[START][s]).abs().max() > 0
    llr = (c ** 2 - (c - ce) ** 2) / (2 * sd ** 2)
    p1 = (null >= c).mean()
    w, wlo, whi = (c / ce, (c - 1.645 * sd) / ce, (c + 1.645 * sd) / ce) if ce > 0.3 else (np.nan,) * 3
    if not changed:
        verdict = 'no update in window: cannot tell'
    elif np.isnan(w):
        verdict = ('moved toward BOS' if p1 < 0.05 else 'no sign') + ' (no rating expectation: market or lagging)'
    elif p1 < 0.05 and wlo > 0.6:
        verdict = 'took it in, full weight'
    elif p1 < 0.05:
        verdict = 'took it in (weight uncertain)'
    elif whi < 0.5:
        verdict = 'ignored it'
    else:
        verdict = 'leans ignored (too noisy to be sure)'
    rows.append(dict(source=NM[s], d_BOS=round(dA, 2), d_SAS=round(dB, 2), contrast=round(c, 2),
                     expected_if_taken_in=round(ce, 2), weight=round(w, 2), weight_90=f'{wlo:.2f} to {whi:.2f}' if not np.isnan(w) else '',
                     null_sd=round(sd, 2), p_one_sided=round(p1, 3),
                     n_null=len(null), null_from=null_kind, llr=round(llr, 1), changed_any_team=changed,
                     frozen_pct=round(100 * np.mean(frozen)), slope_lag1=round(slopes[0], 2),
                     slope_lag2=round(slopes[1], 2), verdict=verdict))

R = pd.DataFrame(rows)
out = os.path.join(HERE, f'results_{START}_{END}.csv')
R.to_csv(out, index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
print(f'window {START} -> {END} ({k} morning{"s" if k > 1 else ""}), surprise BOS+SAS = {surprise:.3f}')
print(R.to_string(index=False)); print('wrote', out)
