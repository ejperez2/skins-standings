# What do the projection sources do when no games are played?
#
# The daily snapshot files are taken at fixed points (team_projection_history.csv: first run after 5 AM CT;
# standings_history.csv: last run of the day), but the sources update at different hours: a morning snapshot can
# land before a slow source (DARKO) has absorbed the previous night's games, and the next morning's snapshot then
# books that catch-up as a "no-game" change. So this uses the git history of standings_history.csv instead: each
# run rewrites the day's row, so every commit is a timestamped reading of every source's per-player totals.
#
# For each day G with no games:
#   gap day       = first run dated G  -> last run dated G      (late catch-up on the previous night + noise)
#   clean window  = last run dated G   -> last run before 5 PM CT on G+1  (every source has had a full day to
#                   absorb the previous games, and the next games have not started)
# Run from the repo root:  python3 analysis/no_game_day/build.py
import subprocess, io, json, os, warnings
import pandas as pd, numpy as np
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = {'tr': 'team_rankings', 'espn': 'espn_bpi', 'crafted': 'crafted', 'vegas': 'vegas_consensus', 'dnt': 'dnt', 'opta': 'opta',
       'darko': 'darko', 'br': 'basketball_reference', 'cbs': 'cbs_sports', 'weighted': 'weighted_average'}
S = [s for s in SRC if s != 'weighted']
NM = {'tr': 'TeamRankings', 'espn': 'ESPN BPI', 'crafted': 'Crafted', 'vegas': 'Vegas', 'dnt': 'DNT', 'opta': 'Opta',
      'darko': 'DARKO', 'br': 'Bball-Ref', 'cbs': 'CBS', 'weighted': 'Weighted avg'}
CT = 'America/Chicago'
git = lambda *a: subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout
REF = 'origin/main'

# Days with no games: the morning snapshots (first run after 5 AM CT, after the previous night's games are final)
# show the same games played on day G and day G+1, so nothing was played on the evening of G
tp = pd.read_csv('team_projection_history.csv')
gsum = tp[tp.date >= '2026-10-27'].assign(g=lambda x: x.wins + x.losses).groupby('date').g.sum()
md = gsum.index.tolist()
gaps = [md[i - 1] for i in range(1, len(md)) if gsum.iloc[i] == gsum.iloc[i - 1]]
sh = pd.read_csv('standings_history.csv')
sh = sh[sh.date >= '2026-10-27']
dates = sorted(sh.date.unique())
latest_date = dates[-1]

def readings(start, end):
    """Every commit of standings_history.csv between two CT times: (time, row date, per-player source values)."""
    out = []
    log = git('log', '--reverse', '--format=%H %cI', f'--since={start.tz_convert("UTC").isoformat()}',
              f'--until={end.tz_convert("UTC").isoformat()}', REF, '--', 'standings_history.csv')
    for line in filter(None, log.split('\n')):
        h, ts = line.split()
        df = pd.read_csv(io.StringIO(git('show', f'{h}:standings_history.csv')))
        d = df[df.date == df.date.max()].set_index('player')
        out.append(dict(t=pd.Timestamp(ts).tz_convert(CT), date=d.date.iloc[0], act=d.actual_skins.to_dict(),
                        v={s: d[c].to_dict() for s, c in SRC.items()}))
    return out

def move(a, b, s):   # mean absolute change across players, in skins
    return float(np.mean([abs(b['v'][s][p] - a['v'][s][p]) for p in a['v'][s]]))

windows = []
for g in gaps:
    G = pd.Timestamp(g).tz_localize(CT)
    rd = readings(G - pd.Timedelta(hours=12), G + pd.Timedelta(days=1, hours=17))
    on_g = [r for r in rd if r['date'] == g]
    nxt = [r for r in rd if r['date'] > g and r['t'] < G + pd.Timedelta(days=1, hours=17)]
    if not on_g or not nxt:
        continue
    start, end = on_g[-1], nxt[-1]
    assert start['act'] == end['act'], f'games were played inside the clean window for {g}'
    w = dict(gap=g, start=start['t'].isoformat(), end=end['t'].isoformat(), first=on_g[0]['t'].isoformat(),
             clean={s: round(move(start, end, s), 2) for s in SRC},
             gapday={s: round(move(on_g[0], on_g[-1], s), 2) for s in SRC},
             players={p: {s: round(end['v'][s][p] - start['v'][s][p], 2) for s in SRC} for p in start['v']['tr']},
             timeline=[dict(t=r['t'].isoformat(), d=r['date'], games=r['act'] != rd[i - 1]['act'] if i else False,
                            m={s: round(move(rd[i - 1], r, s), 2) for s in SRC} if i else None) for i, r in enumerate(rd)],
             partial=(end['date'] == latest_date))
    windows.append(w)

# Game-day baseline: day-over-day change of the daily rows (last run of each day), mean absolute across players
piv = {s: sh.pivot(index='date', columns='player', values=c) for s, c in SRC.items()}
after_gap = {str((pd.Timestamp(g) + pd.Timedelta(days=1)).date()) for g in gaps}
game_days = [d for d in dates[1:] if d not in after_gap]
base = {s: round(float(piv[s].diff().loc[game_days].abs().mean(axis=1).mean()), 2) for s in SRC}

# Team level (only available as the morning snapshots): latest pair without games
tp = tp.sort_values(['team', 'date']); tp['g'] = tp.wins + tp.losses
g_last = gaps[-1]; i = md.index(g_last)
snap = lambda d: tp[tp.date == d].set_index('team')
a0, b0, p0 = snap(g_last), snap(md[i + 1]), snap(md[i - 1])
played = ((a0.g - p0.g) > 0)
dt = (b0[S + ['weighted']] - a0[S + ['weighted']]).round(2)
team = dict(prev=g_last, latest=md[i + 1], played=list(played[played].index),
            teams=[{'team': tm, 'v': {s: float(dt.loc[tm, s]) for s in S + ['weighted']}} for tm in dt.index],
            split={s: {'played': round(float(dt[s][played].abs().mean()), 2), 'rest': round(float(dt[s][~played].abs().mean()), 2)} for s in S})
lw = windows[-1]
wp = {}
for p_ in lw['players']:
    r0 = git('log', '-1', '--format=%H', f'--until={pd.Timestamp(lw["start"]).tz_convert("UTC").isoformat()}', REF, '--', 'standings_history.csv').strip()
    r1 = git('log', '-1', '--format=%H', f'--until={pd.Timestamp(lw["end"]).tz_convert("UTC").isoformat()}', REF, '--', 'standings_history.csv').strip()
    f = lambda h: pd.read_csv(io.StringIO(git('show', f'{h}:standings_history.csv'))).pipe(lambda d: d[d.date == d.date.max()]).set_index('player').win_prob
    wp = {pp: [round(float(f(r0)[pp]), 4), round(float(f(r1)[pp]), 4)] for pp in lw['players']}
    break
out = dict(names=NM, order=S, windows=windows, base=base, gaps=gaps, team=team, wp=wp)
tpl = open(os.path.join(HERE, 'template.html')).read()
open(os.path.join(HERE, 'no_game_day.html'), 'w').write(tpl.replace('__DATA__', json.dumps(out)))
print('days without games:', gaps)
for w in windows:
    print(w['gap'], 'clean window', w['start'][5:16], '->', w['end'][5:16])
    print('   clean ', w['clean']); print('   gapday', w['gapday'])
print('game-day baseline', base)
