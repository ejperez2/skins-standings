# Rebuilds Kalshi's projected wins for every day since Oct 20, 2026 from its public price history (the page only started
# recording them on Dec 27). Writes kalshi_backfill.csv next to this script, and kalshi_quotes_backfill.csv.gz (every
# threshold's bid and ask in percent, Oct 20 - Dec 26; the page saves its own from Dec 27). Run from anywhere; about 6 requests in total:
#   python3 analysis/model_clusters/kalshi_backfill.py [folder with already-downloaded candlestick JSON files]
# Each row is dated D and uses the last daily quote before midnight Eastern at the start of D, the closest match to the page's
# morning snapshot of D. West Coast games that end after midnight are therefore missed until the next day.
# Projection: same method as index.qmd (kalshi_median).
import csv, glob, gzip, io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from statistics import NormalDist
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
API = 'https://api.elections.kalshi.com/trade-api/v2/'
START, MAX_SPREAD, ND = '2026-10-20', 25, NormalDist()

def get(path, **q):
    for i in range(8):
        try:
            with urllib.request.urlopen(API + path + '?' + urllib.parse.urlencode(q, safe=','), timeout=30) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            time.sleep(5)
    raise SystemExit('Kalshi rate limit')

def candles():
    if len(sys.argv) > 1:
        for f in glob.glob(os.path.join(sys.argv[1], '*.json')): yield from json.load(open(f))['markets']
        return
    ev = get('events', series_ticker='KXNBAWINS', status='open', with_nested_markets='true', limit=200)['events']
    tk = [m['ticker'] for e in ev for m in e['markets']]
    t0 = int(datetime(2026, 10, 18, tzinfo=timezone.utc).timestamp())
    for i in range(0, len(tk), 72):
        time.sleep(2)
        yield from get('markets/candlesticks', market_tickers=','.join(tk[i:i + 72]), start_ts=t0, end_ts=int(time.time()), period_interval=1440)['markets']

def median(q):   # q: {N: (bid, ask)}
    pts = sorted((n - .5, (b + a) / 2) for n, (b, a) in q.items() if a > 0 and a - b <= MAX_SPREAD / 100 + 1e-9)
    x, p = [], []
    for n, v in pts: x.append(n); p.append(min(v, p[-1]) if p else v)
    if len(p) < 2 or p[0] < .5 or p[-1] >= .5: return None
    i = max(j for j, v in enumerate(p) if v >= .5)
    z = [ND.inv_cdf(min(max(v, .005), .995)) for v in p[i:i + 2]]
    return x[i] + (x[i + 1] - x[i]) * z[0] / (z[0] - z[1])

abbr = {a: t for t, a in re.findall(r'"([A-Za-z0-9 .]+?)",\s+"\w+",\s+"([A-Z]{3})",\s+"[WL]"', open(os.path.join(ROOT, 'index.qmd')).read())}
Q = defaultdict(dict)   # (date, team) -> {N: (bid, ask)}
ET = ZoneInfo('America/New_York')
for m in candles():
    a, n = re.match(r'KXNBAWINS-\d+([A-Z]{3})-(\d+)$', m['market_ticker']).groups()
    for c in m['candlesticks']:
        t = datetime.fromtimestamp(c['end_period_ts'], ET)
        b, k = c['yes_bid'].get('close_dollars'), c['yes_ask'].get('close_dollars')
        if t.hour == 0 and b is not None and k is not None: Q[(t.strftime('%Y-%m-%d'), abbr[a])][int(n)] = (float(b), float(k))
rows = [(d, t, v) for (d, t), q in sorted(Q.items()) if d >= START and (v := median(q)) is not None]
with open(os.path.join(HERE, 'kalshi_backfill.csv'), 'w', newline='') as f:
    w = csv.writer(f, lineterminator='\n'); w.writerow(['date', 'team', 'kalshi']); w.writerows((d, t, f'{v:.2f}') for d, t, v in rows)
with gzip.GzipFile(os.path.join(HERE, 'kalshi_quotes_backfill.csv.gz'), 'wb', mtime=0) as z, io.TextIOWrapper(z, newline='') as f:
    w = csv.writer(f, lineterminator='\n'); w.writerow(['date', 'team', 'line', 'bid', 'ask'])
    w.writerows((d, t, n, round(100 * b, 3), round(100 * a, 3)) for (d, t), q in sorted(Q.items()) if START <= d <= '2026-12-26' for n, (b, a) in sorted(q.items()))
print(len(rows), 'rows,', len({r[0] for r in rows}), 'days,', rows[0][0], 'to', rows[-1][0])
