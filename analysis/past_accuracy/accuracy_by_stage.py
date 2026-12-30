# Accuracy of each projection source by season stage, 2022-23 to 2025-26, and all four seasons combined.
# Inputs: archive/history/player_snapshots_2022-25.csv (last snapshot of each day), archive/2025-26/standings_history.csv,
#         archive/history/rosters_and_finals_2022-26.csv (final wins -> each player's final skins).
# Per season and day: error = projected skins - final skins for every player; RMSE over the players (5 in 2022-23, 6 after).
# A source counts on a day only if it has every player. rmse7 = mean of the source's last 7 daily RMSEs.
# Season progress = team-games played / (teams x 82). Rank 1 = lowest rmse7 among that day's sources.
# Combined: each season's rows are put in 1%-of-season bins (mean within the bin), then averaged over the seasons that
# have the source (at least 2). Only sources tracked in 3+ seasons are combined.
# Vegas caveat: before 2025-26 its lines were not collected every day (2023-24: from Nov 29, on 129 of 162 snapshot
# days, the player totals moved on only 30; 2024-25: moved on 71 of 161; 2025-26: 141 of 180), so stale lines count
# against it here.
# Usage (repo root): python3 analysis/past_accuracy/accuracy_by_stage.py
#   writes analysis/past_accuracy/accuracy_by_stage.json (every row) and site_data.json (compact, read by index.qmd)
import json, os, sys, numpy as np, pandas as pd
R = (sys.argv[1].rstrip('/') + '/') if len(sys.argv) > 1 else './'
HERE = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'accuracy_by_stage.json')
p = pd.read_csv(R + 'archive/history/player_snapshots_2022-25.csv')
p['date'] = p.timestamp.str[:10]
p = p.sort_values('timestamp').groupby(['season', 'date', 'player']).last().reset_index()
p = p.rename(columns={'vegas': 'Vegas', 'tr': 'TeamRankings', 'espn': 'ESPN BPI', 'cbs': 'CBS', 'bbr': 'BB-Ref',
                      'avg': 'Source avg', 'nf': 'numberFire', '538': 'FiveThirtyEight', 'pyth': 'Pythagorean'})
a = pd.read_csv(R + 'archive/2025-26/standings_history.csv').rename(columns={
    'vegas_consensus': 'Vegas', 'team_rankings': 'TeamRankings', 'espn_bpi': 'ESPN BPI', 'cbs_sports': 'CBS',
    'basketball_reference': 'BB-Ref', 'projection_average': 'Source avg', 'weighted_average': 'Weighted avg',
    'actual_skins': 'skins'})
a['season'] = '2025-26'
a['games_played'] = a.skins / a.skins_pct
r = pd.read_csv(R + 'archive/history/rosters_and_finals_2022-26.csv')
r['sk'] = np.where(r.pick == 'W', r.final_wins, 82 - r.final_wins)
fin = r.groupby(['season', 'player']).agg(final=('sk', 'sum'), n=('sk', 'size')).reset_index()
D = pd.concat([p, a]).merge(fin, on=['season', 'player'])
D['Current pace'] = np.where(D.games_played > 0, D.skins / D.games_played * 82 * D.n, np.nan)
MODELS = ['Vegas', 'Weighted avg', 'Source avg', 'ESPN BPI', 'TeamRankings', 'CBS', 'BB-Ref', 'Current pace',
          'numberFire', 'FiveThirtyEight', 'Pythagorean']
rows = []
for season, g in D.groupby('season'):
    g = g[g.date < g.date.max()]                      # the last day is the final result itself
    npl = g.player.nunique()
    tot = g.groupby('date').agg(gp=('games_played', 'sum'), n=('n', 'sum'))
    prog = tot.gp / (tot.n * 82)
    for d, gd in g.groupby('date'):
        gd = gd.set_index('player')
        if len(gd) < npl:
            continue
        for m in MODELS:
            if m not in gd or gd[m].isna().any():
                continue
            e = gd[m] - gd.final
            rows.append(dict(season=season, date=d, pct=round(100 * prog[d], 2), model=m,
                             rmse=float(np.sqrt((e ** 2).mean())), mae=float(e.abs().mean()), bias=float(e.mean()),
                             rank_corr=float(gd[m].rank().corr(gd.final.rank())),
                             exact_places=int((gd[m].rank(ascending=False) == gd.final.rank(ascending=False)).sum()),
                             picked_winner=float(gd[m].idxmax() == gd.final.idxmax()), players=npl))
S = pd.DataFrame(rows).sort_values(['season', 'model', 'date'])
S['rmse7'] = S.groupby(['season', 'model']).rmse.transform(lambda x: x.rolling(7, min_periods=1).mean())
S['rank'] = S.groupby(['season', 'date']).rmse7.rank(method='min')
S['n_seasons'] = 1
# the day nearest 31.1% of each season (printed below), and weekly samples anchored on it among days with every source of that season
# ('full' marks those days; the live page samples them weekly from the day nearest this season's progress instead)
S['at311'] = False
S['sample'] = False
S['full'] = False
for season, g in S.groupby('season'):
    days = g.groupby('date').agg(pct=('pct', 'first'), k=('model', 'size'))
    at = (days.pct - 31.1).abs().idxmin()
    S.loc[(S.season == season) & (S.date == at), 'at311'] = True
    lastset = set(g[g.date == g.date.max()].model)          # every source still tracked at the end of the season
    have = g.groupby('date').model.apply(set)
    full = [dd for dd in days.index if lastset <= have[dd]]
    i0 = min(range(len(full)), key=lambda i: abs(days.pct[full[i]] - 31.1))
    keep = [dd for i, dd in enumerate(full) if (i - i0) % 7 == 0] + [full[-1]]
    S.loc[(S.season == season) & S.date.isin(keep), 'sample'] = True
    S.loc[(S.season == season) & S.date.isin(full), 'full'] = True
# combined
COMB = [m for m in MODELS if S[S.model == m].season.nunique() >= 3 and m != 'numberFire']
S['bin'] = S.pct.round().astype(int)
cols = ['rmse', 'rmse7', 'mae', 'bias', 'rank_corr', 'exact_places', 'picked_winner']
def combine(src, label):
    b = src[src.model.isin(COMB)].groupby(['model', 'bin', 'season'])[cols].mean().reset_index()
    C = b.groupby(['model', 'bin'])[cols].mean().join(b.groupby(['model', 'bin']).season.nunique().rename('n_seasons')).reset_index()
    C = C[(C.n_seasons >= 2) & (C.bin < 100)]
    C['rank'] = C.groupby('bin').rmse7.rank(method='min')
    C['season'] = label; C['date'] = None; C['pct'] = C.bin.astype(float); C['players'] = None
    C['at311'] = C.bin == 31
    fullbins = sorted(x for x, k in C.groupby('bin').size().items() if k == len(COMB))
    C['sample'] = C.bin.isin([x for x in fullbins if (x - 31) % 4 == 0] + [fullbins[-1]])
    C['full'] = C.bin.isin(fullbins)
    return C.drop(columns='bin')
# 'all': every season; 'vegas3': only the three seasons with Vegas (2023-24 to 2025-26), so Vegas is compared like for like
A = pd.concat([S.drop(columns='bin'), combine(S, 'all'), combine(S[S.season != '2022-23'], 'vegas3')])
for c in ['rmse', 'rmse7', 'mae', 'bias']:
    A[c] = A[c].round(2)
for c in ['rank_corr', 'exact_places', 'picked_winner']:
    A[c] = A[c].round(3)
A['rank'] = A['rank'].astype(int)
A = A.sort_values(['season', 'pct', 'rank'])
A = A.astype(object).where(pd.notna(A), None)
meta = [{'label': 'accuracy_by_stage.py', 'value': open(__file__).read(), 'type': 'code', 'lang': 'python'},
        {'label': 'Inputs', 'value': 'archive/history/player_snapshots_2022-25.csv, archive/2025-26/standings_history.csv, archive/history/rosters_and_finals_2022-26.csv'},
        {'label': 'Combined sources', 'value': ', '.join(COMB)}]
json.dump({'rows': A.to_dict('records'), 'meta': meta}, open(out, 'w'))
# compact copy for the live page: per view, the ranking table on every day of the season (every 1% bin in a combined
# view; index.qmd shows the one nearest this season's progress on render), each source's error by season share, and its
# rank on every day with all sources (index.qmd samples these weekly, or every 4% combined, anchored on that same point)
VIEWS = ['2025-26', '2024-25', '2023-24', '2022-23', 'all', 'vegas3']
site = {}
for v in VIEWS:
    x = A[A.season == v]
    if x.date.notna().any():
        # one day per 0.1% of the season: the share stands still over the All-Star break, on nights off, before opening
        # night and after the last game, and every such day would be its own point (and its own set of rows in the chart's
        # hover box and the table). Keep the last day at each share; at 100%, the first (later days grade a finished season)
        dd = x.groupby('date').pct.first().round(1).reset_index().sort_values('date')
        x = x[x.date.isin(pd.concat([dd[dd.pct < 100].drop_duplicates('pct', keep='last'), dd[dd.pct >= 100].head(1)]).date)]
    tables = [[float(pc), t.date.iloc[0],
               [[r.model, int(r['rank']), r.rmse7, r.mae, r.bias, r.rank_corr, r.exact_places, r.picked_winner, int(r.n_seasons)]
                for _, r in t.sort_values(['rank', 'rmse7']).iterrows()]]
              for pc, t in x.groupby('pct', sort=True)]
    site[v] = {
        'tables': tables,
        'err': {m: [[round(a, 1), b] for a, b in zip(g.pct, g.rmse7)] for m, g in x.sort_values('pct').groupby('model')},
        'rank': {m: [[round(a, 1), int(b)] for a, b in zip(g.pct, g['rank'])] for m, g in x[x['full']].sort_values('pct').groupby('model')},
    }
json.dump(site, open(os.path.join(HERE, 'site_data.json'), 'w'), separators=(',', ':'))
print(len(A), COMB)
for s in ['2022-23', '2023-24', '2024-25', '2025-26', 'all', 'vegas3']:
    x = A[(A.season == s) & A.at311]
    print(s, x.date.iloc[0], x.pct.iloc[0], ' | '.join(f"{m} {v}" for m, v in zip(x.model, x.rmse7)))
