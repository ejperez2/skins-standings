# Which projection source does bayesRatings track most closely?   python3 analysis/bayes_similarity/compare.py
# Uses every day team_projection_history.csv has a full bayesRatings snapshot, plus the Dec 24, 2026 numbers saved
# here (taken from the site before the page tracked it). Rows are ranked by average gap in projected wins per team.
#   gap      average absolute gap in projected final wins
#   shape    same, after removing how far each source spreads teams from the league average (opinion, not boldness)
#   r_diff   correlation of the two sources' disagreements with the average of the other sources
#   closest  share of 4,000 resamples of the 30 teams in which the source has the smallest gap
#   moves    correlation of day-to-day changes (needs 10+ days of snapshots)
import os
import numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.join(here, '..', '..')
h = pd.read_csv(os.path.join(root, 'team_projection_history.csv'))
if 'bayes' not in h: h['bayes'] = np.nan
seed = pd.read_csv(os.path.join(here, 'bayes_2026-12-24.csv')).rename(columns={'bayes': 'seed'})
h = h.merge(seed, on=['date', 'team'], how='left')
h['bayes'] = h.bayes.fillna(h.pop('seed'))
NAMES = dict(tr='TeamRankings', espn='ESPN BPI', cbs='CBS', vegas='Vegas', br='BB-Ref', opta='Opta', darko='DARKO',
             dnt='Dunks & Threes', crafted='Crafted NBA')
S = list(NAMES)
d = h.dropna(subset=S + ['bayes'])
d = d[d.groupby('date').team.transform('count') == 30].sort_values(['date', 'team'])
days = d.date.nunique()

def shape(x):   # spread removed, per day: every source scaled to the same standard deviation
    g = x.groupby(d.date)
    return (x - g.transform('mean')) / g.transform('std') * d.vegas.groupby(d.date).transform('std')

per_team = pd.DataFrame({s: (d[s] - d.bayes).abs().groupby(d.team).mean() for s in S})
rng = np.random.default_rng(2026)
picks = per_team.values[rng.integers(0, 30, (4000, 30))].mean(1).argmin(1)
out = pd.DataFrame({'gap': per_team.mean(),
                    'shape': {s: (shape(d[s]) - shape(d.bayes)).abs().mean() for s in S},
                    'r_diff': {s: np.corrcoef(d[s] - d[[x for x in S if x != s]].mean(axis=1),
                                              d.bayes - d[[x for x in S if x != s]].mean(axis=1))[0, 1] for s in S},
                    'closest': {s: (picks == i).mean() for i, s in enumerate(S)}})
if days >= 10:
    m = d.set_index(['team', 'date'])[S + ['bayes']].groupby('team').diff().dropna()
    out['moves'] = m[S].corrwith(m.bayes)
print(f'{days} day(s), {d.date.min()} to {d.date.max()}')
print(out.sort_values('gap').rename(index=NAMES).round(2).to_string())
spread = d[S + ['bayes']].std().rename({**NAMES, 'bayes': 'bayesRatings'}).round(2)
print('\nSpread of projected wins (standard deviation):\n' + spread.sort_values().to_string())
