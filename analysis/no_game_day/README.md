# What the models do on a day without games

Finds every pair of consecutive daily snapshots with no completed games in between (so far Nov 3→4, Nov 26→27
and Dec 9→10) and measures how much each source moved anyway: its noise floor, compared with its game-day
movement. It also checks which sources were still catching up on the previous night's games, and how much
player totals moved with no new results.

Open `no_game_day.html` in a browser. To rebuild after the next day without games, from the repo root:

    python3 analysis/no_game_day/build.py

The page always describes the most recent pair without games.
