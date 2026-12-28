# Builds analysis/model_clusters/model_clusters.html from the repo's history CSVs.
# Run from the repo root:  python3 analysis/model_clusters/build.py
# Kalshi: recorded by the page since Dec 27, 2026; earlier days come from kalshi_backfill.csv (see kalshi_backfill.py).
# bayesRatings: recorded since Dec 26, 2026 plus the Dec 24 numbers in ../bayes_similarity, so it is only in the latest-day figures.
# Vegas: before Dec 13, 2026 its lines were blended with a stale feed (README, Vegas Consensus), so its history starts there.
import json, os, re
from collections import Counter
from itertools import combinations
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
NM = dict(vegas='Vegas', kalshi='Kalshi', tr='TeamRankings', crafted='Crafted', bayes='bayesRatings', opta='Opta', br='BB-Ref', darko='DARKO',
          espn='ESPN BPI', dnt='D&T', cbs='CBS')
CL = dict(vegas=0, kalshi=0, tr=1, crafted=1, bayes=1, opta=1, br=1, darko=1, espn=2, dnt=2, cbs=2)
A = list(NM); T = [s for s in A if s != 'bayes']            # T: sources with a season-long history
MK, FAM, OWN = [[s for s in A if CL[s] == c] for c in (0, 1, 2)]
MOD = [s for s in T if CL[s] != 0]                          # the 8 non-market sources with history
START, CLEAN = '2026-10-27', '2026-12-13'                   # first day all report / first day of clean Vegas lines
f = lambda x, d=2: None if pd.isna(x) else round(float(x), d)
mat = lambda M, d=2: [[f(v, d) for v in r] for r in np.asarray(M)]

p = pd.read_csv('team_projection_history.csv')
p = p.merge(pd.read_csv(os.path.join(HERE, 'kalshi_backfill.csv')).rename(columns={'kalshi': 'kb'}), how='left', on=['date', 'team'])
p = p.sort_values(['team', 'date'])
last_kb = p.dropna(subset=['kb']).date.max()
p['kh'] = p.groupby('team').kb.ffill().where(p.date <= last_kb).fillna(p.kalshi)   # history: rebuilt series, a day without a usable quote keeps the last one
p['kl'] = p.kalshi.fillna(p.kh)                                                    # latest day: what the page recorded
dr = pd.DataFrame(re.findall(r'"([A-Za-z0-9 .]+?)",\s+"(Eristeo|Brian|Adam)",\s+"([A-Z]{3})",\s+"([WL])"', open('index.qmd').read()),
                  columns=['team', 'player', 'abbr', 'pick'])
L = p.assign(kalshi=p.kl); L = L[L[A].notna().all(axis=1)]
L = L[L.groupby('date').team.transform('size') == 30]; latest = L.date.max(); L = L[L.date == latest].reset_index(drop=True)
p['kalshi'] = p.kh
h = p[(p.date >= START) & (p.date <= latest)]
ok = h[T].notna().all(axis=1).groupby(h.date).sum(); full = [d for d in ok.index if ok[d] == 30]
days = {d: g for d, g in h.groupby('date') if d in full}; cdays = [d for d in full if d >= CLEAN]

gap = lambda g, S: pd.DataFrame([[(g[a] - g[b]).abs().mean() for b in S] for a in S], S, S)
def pavg(M, X, Y): return float(np.mean([M.loc[a, b] for a in X for b in Y if a != b]))
def destretch(g, S):    # what is left of each source after fitting it to the all-source average (own intercept and slope)
    c = g[S].mean(axis=1); fit = {s: np.polyfit(c, g[s], 1) for s in S}
    r = pd.DataFrame({s: g[s] - np.polyval(fit[s], c) for s in S}); dev = g[S].sub(c, axis=0)
    return r, {s: float(fit[s][0]) for s in S}, 1 - float((r ** 2).values.sum() / (dev ** 2).values.sum())
def clusters(M, k):     # average linkage
    G = [[s] for s in M.index]
    while len(G) > k:
        _, i, j = min((np.mean([M.loc[a, b] for a in G[i] for b in G[j]]), i, j) for i, j in combinations(range(len(G)), 2))
        G[i] += G.pop(j)
    return G

# --- latest day, all 11 ---
D = gap(L, A); res, slope, share = destretch(L, A); R = gap(res, A)
n = len(A); J = np.eye(n) - 1 / n; w, v = np.linalg.eigh(-.5 * J @ (D.values ** 2) @ J); i2 = w.argsort()[::-1][:2]
xy = v[:, i2] * np.sqrt(w[i2])
# --- history, 10 sources ---
Dc = gap(h[h.date >= CLEAN], T); hs = {d: destretch(g, T) for d, g in days.items()}
share_t = [hs[d][2] for d in full]
def co(ds, k=4):
    C = Counter()
    for d in ds:
        for G in clusters(gap(days[d], T), k):
            for a in G:
                for b in G: C[a, b] += 1
    return [[round(C[a, b] / len(ds), 2) for b in T] for a in T]
chg = lambda k, frm: h[h.date >= frm].groupby('team')[T].diff(k).dropna().corr()
d1 = h[h.date >= CLEAN].groupby('team')[T].diff(); d1['team'] = h.team; lag = {}
for s in T:
    o = d1[[x for x in T if x != s]].mean(axis=1)
    lag[s] = [f(o.corr(d1.groupby('team')[s].shift(-k))) for k in (0, 1)]
ot = []
for d in full:
    M = gap(days[d], T); m = [x for x in FAM if x in T]
    ot.append(dict(d=d, all=f(M.values[np.triu_indices(len(T), 1)].mean()), fam=f(pavg(M, m, m)), mk=f(pavg(M, ['kalshi'], m)), own=f(pavg(M, OWN, m)), vk=f(M.loc['vegas', 'kalshi'])))

# --- teams and players: skins are wins for a W pick, losses for an L pick ---
L = L.merge(dr, on='team'); sg = np.where(L.pick == 'W', 1, -1); rest = [s for s in A if s not in MK]
L['cons'] = L[A].mean(axis=1); L['mk'] = L[MK].mean(axis=1); L['md'] = L[rest].mean(axis=1); L['eff'] = sg * (L.mk - L.md)
teams = [dict(team=r.team, abbr=r.abbr, player=r.player, pick=r.pick, wins=int(r.wins), losses=int(r.losses), cons=f(r.cons, 1), mk=f(r.mk, 1), md=f(r.md, 1),
              eff=f(r.eff), v={s: f(getattr(r, s), 1) for s in A}) for r in L.sort_values('cons', ascending=False).itertuples()]
q = h.merge(dr, on='team'); q = q[q.date.isin(full)]
for s in T: q[s] = np.where(q.pick == 'W', q[s], 82 - q[s])
tot = q.groupby(['player', 'date'])[T].sum(); pl = {}
for a in ('Eristeo', 'Brian', 'Adam'):
    x = tot.loc[a]; pl[a] = dict(mk=x.kalshi.round(1).tolist(), fam=x[[s for s in FAM if s in T]].mean(axis=1).round(1).tolist(), own=x[OWN].mean(axis=1).round(1).tolist())
latest_pl = {a: {s: f(np.where(g.pick == 'W', g[s], 82 - g[s]).sum(), 1) for s in A} for a, g in L.groupby('player')}

# --- against results: graded on the games played after each start date ---
W = lambda c: p.pivot(index='date', columns='team', values=c)
P = {s: W(s) for s in T}; win, lost = W('wins'), W('losses'); G = win + lost; rng = np.random.default_rng(0); cal = {}; errc = None
for d0 in (START, '2026-11-10', '2026-11-24', CLEAN):
    ng = G.loc[latest] - G.loc[d0]; act = win.loc[latest] - win.loc[d0]; rem = 82 - G.loc[d0]
    S = [s for s in T if d0 >= CLEAN or s != 'vegas']; ex = pd.DataFrame({s: (P[s].loc[d0] - win.loc[d0]) / rem * ng for s in S})
    err = ex.sub(act, axis=0); boot = rng.integers(0, 30, (4000, 30)); o = {}
    mae = err.abs(); best = mae.mean().idxmin()
    for s in S:
        x, y = (ex[s] / ng).values, (act / ng).values; X, Y = x[boot], y[boot]
        b = ((X - X.mean(1, keepdims=True)) * (Y - Y.mean(1, keepdims=True))).sum(1) / ((X - X.mean(1, keepdims=True)) ** 2).sum(1)
        df = (mae[s] - mae[best]).values[boot].mean(1)
        o[s] = dict(b=f(np.polyfit(x, y, 1)[0]), lo=f(np.percentile(b, 5)), hi=f(np.percentile(b, 95)), mae=f(mae[s].mean()), tie=bool(s == best or np.percentile(df, 5) <= 0))
    mods = ex[MOD].mean(axis=1); x, y = (ex.kalshi - mods).values, (act - mods).values
    wt = (x[boot] * y[boot]).sum(1) / (x[boot] ** 2).sum(1)
    cal[d0] = dict(s=o, g=f(ng.mean(), 1), avg=f((ex.mean(axis=1) - act).abs().mean()), closer=int((err.kalshi.abs() < (mods - act).abs()).sum()),
                   w=f((x * y).sum() / (x * x).sum()), wlo=f(np.percentile(wt, 5)), whi=f(np.percentile(wt, 95)), km=f(err.kalshi.abs().mean()), mm=f((mods - act).abs().mean()))
    if d0 == START: errc = err.corr(); errS = S
# --- who moves toward whom: next 7 days' change on today's Kalshi-minus-models gap, from Nov 10; resampled by team ---
M_ = sum(P[s] for s in MOD) / len(MOD); g_ = P['kalshi'] - M_; sel = [d for d in full if d >= '2026-11-10']
x = g_.loc[sel]; ym, yk = (M_.shift(-7) - M_).loc[sel], (P['kalshi'].shift(-7) - P['kalshi']).loc[sel]
def move(y, t): a, b = x.iloc[:, t].values.ravel(), y.iloc[:, t].values.ravel(); k = ~np.isnan(a + b); return np.polyfit(a[k], b[k], 1)[0]
mv = {}
for k, y in (('models', ym), ('kalshi', yk)):
    b = [move(y, rng.integers(0, 30, 30)) for _ in range(600)]; mv[k] = [f(move(y, np.arange(30))), f(np.percentile(b, 5)), f(np.percentile(b, 95))]

out = dict(A=A, T=T, names=NM, cl=CL, latest=latest, ndays=len(full), ncdays=len(cdays), full=full, D=mat(D), R=mat(R), Dc=mat(Dc), xy=mat(xy, 3), var=f(w[i2].sum() / w[w > 0].sum()),
           slope={s: f(slope[s], 3) for s in A}, slope0={s: f(hs[full[0]][1][s], 3) for s in T}, share=f(share), share_avg=f(np.mean(share_t)), share_max=f(max(share_t)),
           gapall=f(D.values[np.triu_indices(n, 1)].mean()), gapres=f(R.values[np.triu_indices(n, 1)].mean()), co=co(full), coc=co(cdays), C7=mat(chg(7, CLEAN)), C7a=mat(chg(7, START)), lag=lag, ot=ot,
           teams=teams, pl=pl, latest_pl=latest_pl, cal=cal, errc=mat(errc), errS=errS, mv=mv, clus=[[NM[s] for s in g] for g in clusters(D, 5)])
tpl = open(os.path.join(HERE, 'template.html')).read()
open(os.path.join(HERE, 'model_clusters.html'), 'w').write(tpl.replace('__DATA__', json.dumps(out)))
print(latest, len(full), 'days;', 'clusters', out['clus']); print('stretch share', share, out['share_avg'], out['share_max'], 'gap', out['gapall'], out['gapres'])
print('vk', [(o['d'], o['vk']) for o in ot[::6]], ot[-1]); print('move', mv); print('lag', lag)
for d, c in cal.items(): print(d, {k: v for k, v in c.items() if k != 's'}, {s: (v['mae'], v['b'], v['tie']) for s, v in c['s'].items()})
print({a: round(sum(t['eff'] for t in teams if t['player'] == a), 1) for a in pl}); print('err corr', round(errc.values[np.triu_indices(len(errS), 1)].mean(), 2), errc.min().min())
