# What do the projection sources do when no games are played?
# Finds every pair of consecutive snapshots with no completed games in between and compares each source's
# movement with its movement on normal game days. Run from the repo root:  python3 analysis/no_game_day/build.py
import pandas as pd, numpy as np, json, os, warnings; warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
S = ['tr', 'espn', 'crafted', 'vegas', 'dnt', 'opta', 'darko', 'br', 'cbs']
NM = {'tr': 'TeamRankings', 'espn': 'ESPN BPI', 'crafted': 'Crafted', 'vegas': 'Vegas', 'dnt': 'DNT', 'opta': 'Opta',
      'darko': 'DARKO', 'br': 'Bball-Ref', 'cbs': 'CBS', 'weighted': 'Weighted avg'}
t = pd.read_csv('team_projection_history.csv').sort_values(['team', 'date'])
t['g'] = t.wins + t.losses
t = t[t.date >= '2026-10-27']          # all 9 sources reporting from here
dates = sorted(t.date.unique())
gsum = t.groupby('date').g.sum()
nog = [dates[i] for i in range(1, len(dates)) if gsum[dates[i]] == gsum[dates[i - 1]]]
snap = lambda d: t[t.date == d].set_index('team')
latest = nog[-1]; prev = dates[dates.index(latest) - 1]; before = dates[dates.index(prev) - 1]
a, b, p = snap(prev), snap(latest), snap(before)
played = ((a.g - p.g) > 0)                 # played the night before the earlier snapshot (late-update check)
d = (b[S + ['weighted']] - a[S + ['weighted']]).round(2)

# Each source's average move per team: every no-game day vs game days
dd = t.groupby('team')[S].diff(); dd['date'] = t.date
per_day = dd.groupby('date')[S].apply(lambda x: x.abs().mean())
game_days = [x for x in per_day.index if x not in nog and x != dates[0]]
noise = {s: {'nog': {x: round(float(per_day.loc[x, s]), 3) for x in nog},
             'game': round(float(per_day.loc[game_days, s].mean()), 3)} for s in S}
split = {s: {'played': round(float(d[s][played].abs().mean()), 2), 'rest': round(float(d[s][~played].abs().mean()), 2)} for s in S}
moved = {s: int((d[s].abs() > 0.05).sum()) for s in S}
total = {s: round(float(b[s].sum() - a[s].sum()), 2) for s in S}

# Player totals, same two snapshots
sh = pd.read_csv('standings_history.csv')
cm = {'tr': 'team_rankings', 'espn': 'espn_bpi', 'crafted': 'crafted', 'vegas': 'vegas_consensus', 'dnt': 'dnt', 'opta': 'opta',
      'darko': 'darko', 'br': 'basketball_reference', 'cbs': 'cbs_sports', 'weighted': 'weighted_average'}
pa, pb = sh[sh.date == prev].set_index('player'), sh[sh.date == latest].set_index('player')
pl = {pp: {s: round(float(pb.loc[pp, c] - pa.loc[pp, c]), 2) for s, c in cm.items()} for pp in pa.index}
wp = {pp: [round(float(pa.loc[pp, 'win_prob']), 4), round(float(pb.loc[pp, 'win_prob']), 4)] for pp in pa.index}

out = dict(names=NM, order=S, prev=prev, latest=latest, nog=nog, played=[x for x in played[played].index],
           teams=[{'team': tm, 'v': {s: float(d.loc[tm, s]) for s in S + ['weighted']}} for tm in d.index],
           noise=noise, split=split, moved=moved, total=total, pl=pl, wp=wp)
tpl = open(os.path.join(HERE, 'template.html')).read()
open(os.path.join(HERE, 'no_game_day.html'), 'w').write(tpl.replace('__DATA__', json.dumps(out)))
print('no-game days:', nog, '| latest', prev, '->', latest, '| played night before:', out['played'])
for s in S: print(f"{s:8} no-game {list(noise[s]['nog'].values())}  game-day {noise[s]['game']}  played {split[s]['played']} rest {split[s]['rest']}")
