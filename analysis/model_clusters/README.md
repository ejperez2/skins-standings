# How the projection models relate

How the 11 projection sources relate to each other: pairwise gaps in projected team wins, groups and how stable they are, stretch
(how far each source pushes teams from .500), markets vs models by team, Vegas vs Kalshi, co-movement and update lag, convergence,
what each group projects for each player, accuracy so far, and how correlated the sources' misses are.

Open `model_clusters.html` in a browser. To rebuild with the latest data, from the repo root:

    python3 analysis/model_clusters/kalshi_backfill.py   # optional: refresh Kalshi's price history (about 6 requests)
    python3 analysis/model_clusters/build.py

`template.html` holds the page; `build.py` reads `team_projection_history.csv`, `kalshi_backfill.csv`, the draft table in `index.qmd`
and `../bayes_similarity/bayes_2026-12-24.csv`, and injects the numbers. Most of the text is computed from the data, but the group
membership (`CL` in `build.py`) and a few sentences are fixed: check them against the printed clusters after a rebuild.

- **Kalshi** before Dec 27, 2026 is rebuilt from its public daily price history (`kalshi_backfill.csv`), using the last quote before
  midnight Eastern. It is within 0.2-0.35 wins per team of the recorded values on the days with both. The same values fill the `kalshi` column of `team_projection_history.csv` and `standings_history.csv` for Oct 20 - Dec 26.
- **bayesRatings** has only been recorded since Dec 24, so it appears only in latest-day views.
- **Vegas** before Dec 13 was blended with a stale feed, so accuracy and market comparisons over longer periods use Kalshi.
- **Correction (Dec 28, 2026):** the Dec 10 version said stretch "explains most" of what separates the sources. It accounted for about
  16% of the disagreement that day, and at most 32% on any day of the season.
