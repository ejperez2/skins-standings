# What the models do on a day without games

Measures how much each projection source moves when no games are played, without being fooled by update timing.

The daily snapshot files are taken at fixed points (`team_projection_history.csv`: first run after 5 AM CT;
`standings_history.csv`: last run of the day), but the sources publish at different hours. A morning snapshot can
land before a slow source (DARKO especially) has absorbed the previous night's games, and the next morning's
snapshot then counts that catch-up as a "no-game" change. So `build.py` reads the git history of
`standings_history.csv`: every run rewrites the day's row, so each commit is a timestamped reading of every source's
per-player totals. For each day G with no games (found from the morning snapshots):

- **day without games**: first run dated G to last run dated G (mostly late catch-up on the previous night)
- **clean window**: last run dated G to the last run before 5 PM CT on G+1 (every source has had a full day to
  catch up, and the next games have not started)

Open `no_game_day.html` in a browser. To rebuild, from the repo root (needs the full git history, not a shallow clone):

    python3 analysis/no_game_day/build.py
