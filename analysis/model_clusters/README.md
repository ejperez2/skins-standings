# Projection model clusters

How the 9 projection sources relate to each other: pairwise gaps in projected team wins, stretch (how far each
source pushes teams from .500), groupings and how stable they are from day to day, co-movement and update lag,
convergence over time, what each group projects for each player, and early calibration against results.

Open `model_clusters.html` in a browser. To rebuild with the latest data, from the repo root:

    python3 analysis/model_clusters/build.py

`template.html` holds the page; `build.py` reads `team_projection_history.csv`, `standings_history.csv` and the
draft table in `index.qmd`, and injects the numbers. The page's text is computed from the data, so it stays
current after a rebuild.
