# Cup final tracer: which sources read which games

The NBA Cup final (Fri Dec 11, 2026, BOS 94 - SAS 84, BOS won at a 43.8% pregame chance) is a real, fully competitive
game that does not count toward the standings. Every source still shows BOS 16-8 and SAS 20-5, so a source can only
react to the final through its team ratings, and only if its data feed carries the game. That makes the final a
tracer: it shows which sources work from an "all games" feed and which from regular-season results only, which
day-to-day agreement between sources cannot show.

`build.py` compares the morning snapshots of Dec 11 (9:21 AM CT, before the final) and Dec 12 (7:23 AM CT). For
each source it takes the change in BOS projected wins minus the change in SAS (which cancels anything that moves
every team) and sets it against:

- **expected if taken in**: what the source moves a team after a regular game, beyond the win or loss itself
  (its rating-only slope, from 600+ single-game team-nights), times this game's surprise for both teams
- **null**: the same BOS-minus-SAS style contrast for every pair of idle teams over the three earlier days without
  games (Nov 3, Nov 26, Dec 9), the source's own noise and rounding on a quiet day

**weight** = contrast / expected: 1 means the final counted like a regular-season game in the ratings, 0 that it
was ignored.

## Results (window Dec 11 -> Dec 12)

| Source | BOS | SAS | Contrast | If taken in | Weight (90% range) | p | Verdict |
|---|---|---|---|---|---|---|---|
| **Opta** | +1.00 | -0.32 | +1.32 | 1.27 | **1.04** (0.38 to 1.70) | 0.005 | **took it in** (point estimate: full weight) |
| **ESPN BPI** | +0.60 | -0.19 | +0.79 | 1.45 | **0.55** (0.07 to 1.02) | 0.04 | **took it in, likely at reduced weight** |
| Vegas | +0.12 | -0.40 | +0.52 | n/a | n/a | <0.001 | market moved toward BOS (win totals don't track ratings, so no expectation) |
| TeamRankings | 0.00 | -0.10 | +0.10 | 1.90 | 0.05 (-0.03 to 0.14) | 0.26 | ignored it |
| Bball-Ref | -0.10 | 0.00 | -0.10 | 2.14 | -0.05 (-0.12 to 0.03) | 0.72 | ignored it |
| Crafted | -0.10 | 0.00 | -0.10 | 1.32 | -0.08 (-0.21 to 0.06) | 0.92 | ignored it |
| DNT | +0.30 | +0.80 | -0.50 | 1.15 | -0.43 (-1.28 to 0.42) | 0.86 | ignored it (noisy: it moved every team ~1 win) |
| DARKO | 0 | 0 | 0 | 0.83 | | | no update for any team: cannot tell yet |
| CBS | 0 | 0 | 0 | 0.67 | | | no update for any team: cannot tell yet |

Checks on the "ignored" calls: Bball-Ref's page is stamped 6:48 AM Dec 12 and Opta's feed 06:09 UTC Dec 12, both
after the final; TeamRankings, Bball-Ref, Crafted and DNT all changed other teams in the window, so they ran and
left BOS and SAS alone. A direct read of DARKO, Opta, Bball-Ref, CBS and TeamRankings at 9:23 AM CT Dec 12 matched
the morning snapshot exactly.

## What it says about shared data

- **Two feeds.** ESPN BPI and Opta read every game; TeamRankings, Basketball-Reference, Crafted and (most likely)
  DNT read regular-season results only. The Vegas win totals moved like a market that watched the game.
- **The feed split cuts across the co-movement clusters** in `analysis/model_clusters`: day to day, ESPN moves with
  TeamRankings and Opta with DARKO, yet here ESPN and Opta took the final in and TeamRankings did not. Their
  agreement comes from similar methods, not a shared game feed, so those pairs are less redundant than their
  co-movement suggests.
- **ESPN at about half weight** fits a model that counts the final as one game among ~25 but tempers it (neutral
  site, or a lower weight for non-standings games); one game cannot separate those.

## Still open: DARKO and CBS

Both changed 22 or more teams on each of the two mornings before (including the Dec 9 day without games) but nothing
at all from Dec 11 to Dec 12. CBS has never before gone a morning without changing some team; DARKO has, on about a
quarter of mornings, so its zero says even less. That fits either a run that did not publish or a model that only re-runs when a game it
counts comes in. Both are slow (their rating move often lands on the second morning), and neither BOS nor SAS plays
on Dec 12, so a two-morning window still isolates the final:

    python3 analysis/cup_tracer/build.py 2026-12-11 2026-12-13

(The null then comes from every two-morning window, which holds games, so it is wider.) A BOS-up, SAS-down contrast
near the expectation means the source took the final in late; a zero, with other teams changed, means it ignored it.

## Caveats

- One game. The verdicts rest on each source's own noise, which is measured, but a single game cannot tell a source
  that discounts non-standings games from one that just happened to move less.
- "Took it in" could also be news from the game (an injury, a rotation change) rather than the result. Opposite
  moves on the two teams, at about the size a regular game produces, point to the result.
- Team values are saved once a day, so sources that publish more often are seen only at the morning snapshot.

To rebuild (from the repo root): `python3 analysis/cup_tracer/build.py`, optionally with `MATCHUPS_DIR` set to a local
Daily Matchups `skins_history` folder (otherwise the pregame odds are read from GitHub). It writes
`results_<start>_<end>.csv` next to this file.
