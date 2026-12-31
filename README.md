# NBA Skins Standings Tracker - Comprehensive Documentation

An automated NBA fantasy league tracking system that scrapes live standings and multiple projection sources to track a 3-player "skins" draft league throughout the 2026-27 season.

## 📊 Table of Contents

- [Project Overview](#project-overview)
- [League Setup](#league-setup)
- [Repository Structure](#repository-structure)
- [Data Sources](#data-sources)
- [Key Calculations](#key-calculations)
- [Display Tables and Charts](#display-tables-and-charts)
- [Automation System](#automation-system)
- [Technical Architecture](#technical-architecture)
- [Troubleshooting Guide](#troubleshooting-guide)
- [Common Issues and Solutions](#common-issues-and-solutions)
- [Maintenance](#maintenance)
- [Development Tips](#development-tips)

---

## 📊 Project Overview

### Skins Concept
Players draft NBA teams and earn "skins" based on either wins (W pick) or losses (L pick). The system:
- Tracks live actual performance from ESPN standings
- Aggregates 6 projection sources (Vegas, TeamRankings, ESPN BPI, CBS Sports, Basketball Reference, and a weighted average)
- Maintains historical trends over time
- Calculates season completion percentage
- Automatically updates 9 times daily via GitHub Actions

### Core Features
- ✅ **Real-time scraping** from 6 independent sources
- ✅ **Historical backfill** for missing data (especially Vegas odds)
- ✅ **Automated deployment** via GitHub Actions
- ✅ **Self-contained HTML** output for easy viewing
- ✅ **Colorblind-friendly** visualizations
- ✅ **Mobile-responsive** tables
- ✅ **Max Projection** tracking for best-case scenarios
- ✅ **Optimized weighted average** using last season's most accurate November weightings

**Live Site**: Automatically deployed to GitHub Pages

---

## 🏀 League Setup

### Players (2026-27)
1. Eristeo
2. Brian
3. Adam

Players are configured once in `PLAYERS` at the top of `index.qmd`; player order, the league-average divisor
and per-player tables all derive from it. (2023-24 through 2025-26 were a 6-player league with 5 teams each;
that data is archived in `archive/2025-26/`.)

### Draft Format
- **Draft Date**: Sunday, October 18, 2026 (season opens Tuesday, October 20, 2026)
- **Total Teams**: 30 NBA teams (3 players × 10 teams each)
- **Draft Type**: Snake draft
- **Pick Range**: Picks 1-30
- **Skins Assignment**: Each team is assigned either "W" (wins) or "L" (losses) as the skins source

### Update Schedule (2026-27, Central time)
Every 4 hours at 6 AM, 10 AM, 2 PM and 6 PM, then hourly 8 PM - 2 AM, plus every push to `main`.

GitHub drops or delays most scheduled triggers on this repo: by Dec 2026 only 2-3 of the 22 a day fired, some 1-15
hours late, and half of those were the wrong daylight-saving line and skipped, so the page sometimes went 20+ hours
without an update. Since Dec 16, 2026 `publish.yml` asks every 30 minutes (`7,37 * * * *`, off the busy :00) and a
small `gate` job decides: a scheduled trigger publishes only if one of the slots above (Central time) has passed since
the last publish (the last commit to `forecast_log.csv`). Whichever trigger arrives first after a slot catches it up;
the rest exit in seconds. Runs share one concurrency group, so two never publish at once.

If GitHub still drops too many, the reliable backstop is an outside scheduler (e.g. cron-job.org, time zone
America/Chicago, at the slot times) sending `POST https://api.github.com/repos/<owner>/skins-standings/actions/workflows/publish.yml/dispatches`
with body `{"ref":"main"}` and a fine-grained token limited to this repo with Actions: read and write. Manual and
dispatched runs always publish.

### Vegas Consensus

> **2026-27 data caveat: this season's Vegas estimates were tainted by the scraper pulling unhelpful data.**
> - **Oct 24 - Dec 12, 2026 (not fixable):** the Vegas number was a 50/50 blend with Action Network, whose lines
>   for several teams were stale, 4-6 wins away from every live sportsbook. Only the blend was saved, so these days
>   cannot be rebuilt; Vegas lagged the other sources throughout.
> - **Dec 14, 2026 (fixed):** the feed's only line for 12 teams was a one-sided Caesars price (over odds only,
>   1-2.5 wins off the main line), which moved Vegas by up to 4 skins for a day. Rebuilt from
>   `vegas_books_history.csv` (also Dallas on Dec 13); the day's win probabilities and `forecast_log.csv` still
>   show what was published.
> - **Dec 13, 2026 (fixed Dec 27):** that morning's `team_projection_history.csv` snapshot was saved before Action
>   Network was dropped, so 29 teams still had the blended line (off by 1.3 wins on average, up to 3.5). Its Vegas and
>   weighted columns now use the Rotowire-only lines in `team_vegas_history.csv`.
>
> When grading Vegas's accuracy, fitting source weights or comparing this season with past ones, treat Vegas
> before Dec 13, 2026 as unreliable, and expect the Dec 13 and Dec 14 forecasts in `forecast_log.csv` to reflect bad lines.

Every sportsbook in Rotowire's win-totals feed (any `<book>_line` column; in Dec 2026 BetRivers, Caesars, MGM
and theScore), each line nudged 0.5 win toward the side its odds favor, then averaged across the books with a
line for the team. A line counts only if the book prices both the over and the under: on Dec 14, 2026 Caesars
was the only book for 12 teams, each with an over price only (+180, -170, ...) 1-2.5 wins off every other book's
main line, and those off-market lines briefly moved Vegas 4 skins. A team with no two-sided book line that day keeps
its previous day's line (no time limit; `scraped = FALSE` in `team_vegas_history.csv`). Each book's raw line and
odds, one-sided ones included, are saved daily to `vegas_books_history.csv`.

Dec 13-14, 2026 Vegas history was rebuilt from `vegas_books_history.csv` under this rule (Dallas on Dec 13; 12 teams
on Dec 14), along with the Dec 13 and Dec 14 `team_projection_history.csv` rows and the Vegas, weighted average, source average
and max projection columns of `standings_history.csv`. Win probabilities and ranges for those days, and
`forecast_log.csv`, are left as published.

Action Network's consensus line was a second feed from Oct 24 to Dec 13, 2026, averaged 50/50 with Rotowire.
It was dropped: for several teams it sat 4-6 wins away from every live Rotowire book at near-even odds (stale),
which made Vegas lag the other sources. Only the blended number was saved in that period, so Vegas history
for Oct 24 - Dec 12, 2026 still includes it and cannot be rebuilt as Rotowire-only.

### Projection Accuracy
Once a day (first run at/after 5 AM Central) the page saves every source's projected wins for every team, plus
each team's record, to `team_projection_history.csv`. The Projection Accuracy section grades each source only
on games played *after* a saved projection: expected wins since then = (projected wins - wins at the time) /
games left x games played since, compared with actual wins since. It shows the average miss (wins per team)
since opening night and over the last 30 days, a .500 baseline, the mix of all sources with a full-league projection (10% steps, exhaustive, graded from the first day
they all have one) that would have missed least, next to the current weights and an equal-weight average, and a trend chart of each source's 30-day miss drawn as the gap to the Weighted Average on the same games (sources more than 0.5 wins behind, and the .500 baseline, are listed in the caption instead of stretching the axis; hovering a legend name greys out every other line). A window is graded once teams average 5+ games in it
(`MIN_GAMES` in `index.qmd`). The **Gap to best (90% range)** column is judged on the since-all-tracked column (from the first day every source had a full-league projection; falls back to last 30 days / since opening before that exists), which is a root-mean-square miss in wins: each daily projection in the window is graded on the games after it, each miss is squared, averaged per team across the snapshots, and the mean across teams is square-rooted. Squared (not absolute) miss because the leader flipped between windows under absolute miss. The gap is each source's score minus the lowest score, with a 90% range from 2,000 resamples of the 30 teams (fixed seed); a range that includes zero means the source cannot be told apart from the best yet. Tried and removed Dec 3, 2026: a Tier 1/Tier 2 max-T split (every source was Tier 1) and a Chance best column (the share of resamples a source had the lowest score: it rewards volatility, so a smooth blend like the Weighted Average scored ~1% and a contrarian BB-Ref ~4%). The Last 30 days column is the average absolute miss over every daily projection. The 30-day trend chart's y axis is fixed at -0.1 to +0.3 wins (sources whose latest gap is above +0.3 are listed under the chart). a dash means fewer than 25
teams in common (`TIER_MIN_TEAMS`). Weights live in `WEIGHTS` near the top of `index.qmd`. Opta, DARKO and Dunks & Threes (added Oct 21, 2026,
after opening night) are graded "since opening" from their first saved snapshot that covers 25+ teams and marked with `*`.
Crafted NBA (added Oct 27, 2026) has its preseason run (Oct 20) backfilled into the opening-night snapshot, so it
is graded from opening night like the core sources.
bayesRatings (added Dec 25, 2026) is in `LATE_ADDED`: it is graded from its first snapshot and joins the last-30-days
column and trend chart, but is left out of the since-all-tracked column, Gap to best and Suggested weights, because
those start on the first day every source has data and would lose two months of grading. Kalshi (added Dec 27, 2026)
is graded from opening night: Oct 20 - Dec 26 was rebuilt from its public price history (see Kalshi projected wins).

#### Past seasons (inside Projection accuracy)
A season picker (default 2025-26; also 2024-25, 2023-24, 2022-23, all four combined, and 2023-24 to 2025-26
combined) shows each source's error against players' final skins (RMSE over the players, 7-day average): a table at
the point of each past season nearest this season's progress today (picked on each render, so it moves with the season), the error by share of the season, and each source's rank. All explanatory text is in collapsed
notes. The charts' hover box adds the date this season reaches the same share (from the ESPN schedule; left out if it
can't be read). Days with the same share (All-Star break, nights off, before opening night, after the last game) are kept
as one point, so each source appears once per share. The data is static: `analysis/past_accuracy/accuracy_by_stage.py` builds `analysis/past_accuracy/site_data.json`
from the archive (`archive/history/player_snapshots_2022-25.csv`, `archive/2025-26/standings_history.csv`,
`archive/history/rosters_and_finals_2022-26.csv`); re-run it only when a season is added.

> **Vegas before 2025-26 is not comprehensive.** Vegas lines were not collected every day in earlier seasons: none
> in 2022-23; in 2023-24 only from Nov 29, and the player totals moved on just 30 of 162 snapshot days; in 2024-25
> on 71 of 161 (2025-26: 141 of 180). Stale lines count against Vegas in this analysis, so its accuracy in those
> seasons, and in the combined views, is understated.

### Bulls & Mavs prediction markets
A second chart (fold "Bulls & Mavs: prediction markets") plots Polymarket and Kalshi prices, saved to `market_history.csv` on every render (scheduled runs and
"Refresh now") until the day's first NBA game tips off, so each past day shows its last pre-game prices (today's point stays live; a source that fails keeps what it saved earlier that day). Both APIs are free and keyless:
Polymarket's Gamma API (`/events?tag_id=745`, events matched by title, `liquidityNum` = dollars of liquidity) and Kalshi's public market-data API
(series `KXNBAPLAYOFF`, `KXNBARECORD` worst, `KXNBASEEDOU` seed #10, `KXNBAWINS` win thresholds; price = bid/ask midpoint, `liq` = open interest in contracts).
Charts: make playoffs and worst record (both sites, with a source toggle), make play-in and 1st pick (Polymarket), seed #10 or better and win thresholds (Kalshi).
Kalshi's draft-lottery series had no open 2027 markets on Nov 24, 2026; add them when they appear. Kalshi can return HTTP 429 under load, so requests retry with a pause.

#### Kalshi projected wins
Kalshi's win-total markets for all 30 teams are a listed source since Dec 27, 2026: shown everywhere the other sources are, graded, and part of Source avg and Max, but not of the weighted average. They are fetched in Step 2 and the Bulls & Mavs chart
reuses the same download, so this adds no requests. If Kalshi refuses (HTTP 429), the last saved projection is used, up to 2 days old, and
nothing new is saved. `kalshi` is the column in `standings_history.csv` and `team_projection_history.csv` (its Dec 27 snapshot was
backfilled from that afternoon's prices, with every team's record unchanged since the morning).
Oct 20 - Dec 26 in both files was rebuilt on Dec 28 from Kalshi's daily price history (`analysis/model_clusters/kalshi_backfill.py`): the last quote before
midnight Eastern, so nothing after the morning snapshot leaks in. It is within 0.2-0.35 wins per team of the recorded values on the two days with
both. One missing value (Dec 21) uses the previous day's. Source avg, Max and win probabilities for those days are left as published.
- `kalshi_projection_history.csv`: one projection per team, with its record at the time. The projection is the win total the market gives a
  50% chance of beating (like a sportsbook line), interpolated between the two "N+ wins" thresholds around 50%. Since Dec 30, 2026 a
  quote over 10 points wide is replaced by that contract's last tight price (up to 10 days old, kept inside today's bid and ask), because contracts
  dropping in and out of use made the projection jump in thin markets (`kalshi_steady`; on 2025-26 prices, next-day reversals fell from 42% to 14% of a
  move and the typical miss barely changed). Quotes of 10-25 points with no tight price to fall back on are used only if the team can't be read
  without them; wider ones are ignored. Earlier days keep the old reading, which was close to identical in this season's busier markets; a team with no usable quote on each side of 50% is not saved that run (an earlier one that day is kept). `oi` = open interest in contracts, all thresholds.
- `kalshi_wins_history.csv`: every threshold's raw bid, ask and open interest, so projections can be rebuilt with another method.

Kalshi traders can see the sportsbook lines, so treat it as a second market reading, not a fully independent source.

### Bulls & Mavs odds trends
A chart of the Bulls' and Mavericks' odds over time, saved once a day to `bpi_history.csv` (the last run before
that day's first NBA game; today's point stays live. Both files were rebuilt this way on Dec 31, 2026). ESPN BPI supplies playoff %, play-in %, projected seed, projected draft slot and 1st-pick %. Basketball-Reference's
[projected draft order](https://www.basketball-reference.com/friv/proj_draft.html) (first table, read by column position)
supplies the chance of two lottery balls, three lottery balls and a bottom-3 record (`ball2`, `ball3`, `bottom3`; a blank cell
means 0%). If one source fails on a run, the other's numbers are still saved and anything already saved for that day is kept.
Neither site keeps history, so each measure's chart starts the day it was first saved (the Basketball-Reference measures start
2026-11-17). The dropdown opens on 1st pick %.

### Refresh Now Button
Always visible in the nav. It POSTs to the Cloudflare Worker `skins-refresh.ejperez2.workers.dev/?repo=skins-standings`
(the same one Daily Matchups uses; the Worker holds the GitHub token and runs `publish.yml`). While the Worker
answers "Unknown page" (this repo not in its allowlist), the button falls back to a GitHub token saved in that
browser under `skinsStandingsToken` (`?admin=reset` removes it). To finish the setup, add `skins-standings`
(workflow `publish.yml`) to the Worker's allowlist and give its token Actions read/write on this repo.

### Chance to Win and Likely Range
Each team's final wins are simulated (10,000 seasons) around its weighted-average projection with a miss
made of two parts, fit on 2025-26 team projections vs final records:
- luck in the games left: `left * p * (1 - p)`
- the projection misjudging the team: `TALENT_SD * talent_fade(left)` (8.6 wins preseason in 2025-26; until
  2026-11-15 the fade was `(left / 82)^1.5`, see "24-season check" below)

Together they reproduce last season's typical miss at every stage (9.7 wins preseason, 6.2 with ~57 games
left, 3.1 with ~27 left). Player totals are summed from their teams in each simulated season. The Chance to
Win cards show each player's odds with the 50% and 80% likely ranges on a shared scale. Once teams
average 12+ games since opening night, `TALENT_SD` is re-estimated from this season's own misses
(`team_projection_history.csv`) and blended in, up to 25% weight (`REFIT_MAX_WEIGHT`; it used to reach 100% by midseason).

Teams on the same roster can miss together. Checked against 2025-26 final records, team-level ranges were
well calibrated all season, but player-level 80% ranges held only ~50-60% of outcomes from ~20 games on:
a roster's skins misses were correlated about 0.30 (`ROSTER_RHO_2526`), far more than random 5-team
groupings of the same teams (1-4% of shuffles). The simulation adds a shared draw per player, signed by
pick so W and L teams lean the same way in skins, with correlation `ROSTER_RHO_FLOOR` = 0.25 applied
in full from opening night. With 10-team rosters that widens mid-season player ranges
about 1.5x. Once teams have played 12+ games since the first snapshot with 20+ games, the correlation is
re-estimated from this season's rosters and blended in, reaching full weight after 41 games, but it never
drops below the 0.25 floor (raised from 0.15 in Nov 2026, below). In 2025-26 alone, 0.20 still left mid-season ranges too narrow (best fit ~0.3-0.4),
while applying any correlation from day 1 made early ranges too wide. Until Nov 2026 the correlation was
therefore phased in from 10 to 25 league games (`RHO_RAMP`). That was dropped (2026-11-08) because it
gave the forecast a built-in direction: on Nov 7 the phase-in held the leader's Chance to Win about 12
points above the day-1 version (87.6% vs 75.0%), a gap that closed by ~25 games with nothing else changing.
Winner log loss on the 2022-26 player backtest (with the league-total constraint) split 2-2 by season, and
day-1 correlation was better on average (0-10 games 1.820 vs 1.902, 10-20 games 1.517 vs 1.541) because it
gives underdogs more credit, which suited the two seasons a longshot won (2022-23, 2023-24). See
`analysis/win_prob_backtest_2026-11-07.md`.

**Four-season check (Oct 2026).** Three earlier seasons were added from the league's spreadsheets
(`archive/history/`: ~160 player-level snapshots per season with exact games played and every source,
plus FanDuel team win totals and final records from Basketball-Reference). Out of sample:
- Team ranges (`TALENT_SD` 8.6, shrink exponent 1.5): a 4-season re-fit is no better on held-out seasons;
  projection quality varies by season (2023-24 better, 2024-25 worse), which the in-season re-fit handles.
- Roster correlation is real in every season but 2025-26 was the high year: best fit per season 0.05,
  0.10, 0.10 (2022-23 to 2024-25) and 0.25 (2025-26); 0.15 over all four. That check found phasing it in from
  opening night to ~25 games scored best on player ranges (0.15 was the floor until Nov 2026; 0.20 was within 0.004 log
  loss of the best); the Nov 2026 winner backtest disagreed, and the phase-in was dropped (above).
- Vegas went stale late in seasons (2025-26: every line froze from Mar 17). The page now leaves Vegas out of
  the weighted average when no line has moved for `VEGAS_FREEZE_DAYS` (3; before the freeze, at least one
  line moved every day) and carries a missing team's previous-day line forward (a 5-day cap was removed Dec 13, 2026).
  `team_vegas_history.csv` marks carried values with `scraped = FALSE`.

**League-total constraint (Nov 2026).** Every game is one win and one loss, so the league always finishes
with 1,230 wins (`LEAGUE_WINS`). Drawn independently, a simulated season's total wandered by about ±45 wins,
which ignored the fact that one team's win is another team's loss. Each simulated season is now conditioned
on the true total: every team's miss is shifted by its share of the covariance with the league total
(joint-normal conditioning, including the roster correlation), then clipped as before. That changes the odds
in a 3-player league where every team is drafted: a roster heavy in W picks gains when the league total
runs high, and that can no longer happen. On 2026-11-07 it moved Chance to Win from 85.6/8.4/6.0 to
87.6/6.2/6.2 (Eristeo/Adam/Brian; Adam has 8 W picks). Backtested on 2022-26 player snapshots it improved
winner log loss slightly in 3 of 4 seasons and at every stage (0-10, 10-20, 20-41 games). Checked and
*not* changed: team misses are not fat-tailed (90 preseason team misses 2023-26, excess kurtosis −0.55, none
beyond 2.5 SD), and widening the early spread helped only in the two seasons with a longshot winner
(2022-23, 2023-24) and hurt in the other two, too few seasons to justify a new `TALENT_SD`.
See `analysis/win_prob_backtest_2026-11-07.md`.

**24-season check and the Odds view toggle (2026-11-15).** `analysis/scrutiny_2026-11-15.md` tested the model on
715 preseason win totals and every game of 2000-2026 (`archive/history/preseason_win_totals_2000-26.csv`,
`games_2000-26.csv`). Findings: the sources weight early results as history says they should (27% on 13 games);
`TALENT_SD` 8.6 is a high-year value (24-season 7.2); real rosters' teams miss together about 0.08-0.18, so 0.25 is the
cautious end; and in past seasons replayed with a league shaped like this one, the default's 61% favourite after 13
games won 78% of the time. Changes made:
- **Fade curve** (`talent_fade`): projection error now falls in proportion to games left (times 0.92 after 10 games and
  0.80 after 40), as in 24 seasons of data, instead of `(left / 82)^1.5`. Nearly identical through ~25 games, wider
  late (with 22 games left: 0.21 of `TALENT_SD` instead of 0.14).
- **Refit cap**: this season's own misses get at most 25% weight in `TALENT_SD`. Across 24 seasons their size had
  correlation 0.3 with later misses at 13-30 games and none at 41, so full weight by midseason mostly added noise.
- **Odds view toggle** on the Chance to Win cards and the "To win" chart: **Cautious** (default: 8.6 and 0.25, leans
  toward the players behind), **Best guess** (7.2 and 0.15, the values history supports; saved as `win_prob_best`,
  backfilled for the season with `analysis/backfill_best.R`), and **Ignore hot start** (retired 2026-12-28, see below; a pessimistic bound
  for the leader). On 2026-11-15: 70 / 78 / 57% for Eristeo.
`MODEL_VERSION` "2026-11-15 schedule sim + history fade + refit cap 25% + roster-corr 0.25 + split ties". Earlier
saved days keep their old default odds (re-running them with the new settings moves them by about a point or less).

**2026-11-25: Best guess is the headline; source weights by fifth of the season.** Checked against *Forecasting:
Principles and Practice* (`analysis/fpp_review_2026-11-25.md`): a forecast should be the best estimate, with a deliberate
lean shown beside it. Best guess (7.2, 0.15) is now the default view and `win_prob`; Cautious (8.6, 0.25) is a toggle
saved as `win_prob_cautious`. The weighted average now takes its weights from `STAGE_WEIGHTS` (section 5 below).
On 2026-11-25 inputs (`analysis/sim_harness.R`): Eristeo / Brian / Adam 74 / 19 / 7% (Cautious 67 / 23 / 10%).
Every published forecast is also appended to `forecast_log.csv`, which is never rewritten.
"Ignore hot start" now runs on the headline settings too (Eristeo 59% -> 66% on 2026-11-25, from the narrower
uncertainty alone; projections unchanged). Its saved history was recomputed with those settings so the chart line is
continuous; the numbers the page showed before are in `forecast_log.csv`.
`MODEL_VERSION` "2026-11-25 best guess default (7.2, 0.15) + stage weights + schedule sim + history fade + refit caps 25% (talent, rho) + split ties".

**2026-12-28: a Kalshi view replaces "Ignore hot start".** It is the Best guess simulation with the same uncertainty settings, but each
team's projected wins come from Kalshi's win-total market instead of the weighted average (a team without a Kalshi number uses the
weighted average; with fewer than 25 covered the view is left out that day). Saved as `win_prob_kalshi` in `standings_history.csv`
(earlier days filled with `analysis/backfill_kalshi_odds.R`) and, from Dec 28, as the last column of `forecast_log.csv`. The old
`win_prob_ignore_hot` columns stay as a record and are no longer filled in. The headline odds and `MODEL_VERSION` are unchanged.

**2026-12-30: the Kalshi view uses Kalshi's full range.** Each team's spread of final wins now comes from its Kalshi prices at every win
threshold, not only the 50% point. Simulated seasons keep their order, so the schedule and the roster correlation (0.15) still link the teams.
A team with fewer than two usable quotes uses its last usable saved ones (up to 45 days old), updated for games played since: new wins are
banked, the implied pace holds for the games left, and the spread narrows with the square root of the games left (`kalshi_age`; in the
2025-26 replay this cut the miss on teams with 2-4 week old prices from 1.4 to 0.9 wins, and the 80% ranges held 87-100% of the time).
With none saved it keeps the model's spread. The Kalshi column in the tables is not affected. Earlier days of `win_prob_kalshi` in `standings_history.csv` were
recalculated the same way (`analysis/backfill_kalshi_odds.R`); `forecast_log.csv` keeps what the page showed at the time, so its
`win_prob_kalshi` changes method on this date. In a 2025-26 replay, Kalshi's team odds came true about as often as stated, and with the roster link
the 80% ranges for player totals held 84% of the time (73% without it). That is one season. The headline odds and `MODEL_VERSION` are unchanged.

**Full specification:** `analysis/MODEL_SPEC.md` (model type, every step and setting, assumptions, limitations).

**Improvements tested (2026-11-08).**
- **Ties for first are split evenly.** They happen in ~0.8% of simulated seasons because skins are whole numbers;
  before, they all went to the first name alphabetically (+0.25 points to Adam on Nov 7). Adopted.
- **Re-weighting the sources** (`analysis/backtest_source_weights.py`, 2023-26 player snapshots, leave-one-season-out):
  weights re-fit on two seasons did worse on the third at every stage (e.g. 15-30 games RMSE 18.5 vs 16.3 skins).
  Equal weights were 1-2% better than the current blend on average but only in 5 of 11 held-out cases. Not changed.
- **Pulling projections toward .500 early** (`analysis/backtest_shrink.py`, team level, leave-one-season-out):
  held-out error worse on average at every stage (<15 games 72.3 vs 69.5). Not adopted.
- **Parameter uncertainty** (drawing `TALENT_SD` and the roster correlation per simulated season): better in
  synthetic leagues in all four seasons (`analysis/synthetic_summary_rho005.txt`). Slightly worse on the real
  leagues (`analysis/backtest_param_uncertainty.py`: winner log loss 1.345 -> 1.352, 3 of 4 seasons worse). It makes
  favourites slightly more likely. Not adopted.
- **Synthetic-league harness** (`analysis/synthetic_leagues.py`): re-drafts each past season into 200 three-player
  leagues with a snake draft that matches this league's 2026-27 draft (rank correlation 0.91 between pick number and
  value). Finding: re-drafted rosters' teams miss together much less than real rosters' do (about 0.06 vs 0.15;
  `analysis/roster_corr_real_vs_synthetic.py`). So the harness can test team-level changes (with a matched
  correlation) but not the roster correlation itself. Real rosters' average is below the 0.25 setting, which leans
  toward underdogs by choice.

**Schedule simulation (2026-11-08).** Every remaining game is now simulated between its two teams, using the
remaining schedule from ESPN's scoreboard (one request per month). Team strengths on a logit scale, plus a home-court edge
(`HOME_EDGE` 0.22, from home teams winning 55.5% of 2022-26 games), are fit so each team's expected final wins equal
its weighted-average projection. Each simulated season shifts each team's strength by a talent miss with the same
spread as before (`TALENT_SD * (left/82)^1.5`, roster-correlated). That shift is scaled so team-level spread matches
the old method, and re-centred because random shifts pull expected records toward .500. The strength-scale roster
correlation is calibrated each run so teams on one roster finish as correlated as `rho_eff` (0.25 → about 0.37 on the
strength scale, because games between teams on the same roster cancel part of it). The NBA Cup's two TBD games per
team are played against a league-average opponent until scheduled. If the schedule can't be read or doesn't fit the
standings, the page falls back to the league-total method, and `model_version` gets " [league-total fallback]".

Why: the league-total method (below) conditioned each simulated season on 1,230 wins but spread the offsetting wins
across all 30 teams, not along the schedule. It made Adam's W-heavy roster move with Eristeo's L-heavy one, a correlation
of 0.27. With the real schedule it is 0.12. On Nov 7 inputs: league total 70.5 / 17.7 / 11.8 → schedule 65.9 / 18.1 /
16.0 (Eristeo / Brian / Adam). Team-level backtest on every archived snapshot of 2022-26 (`analysis/backtest_schedule.py`:
real records and remaining schedules from `archive/history/games_2022-26.csv`, which matches all 120 archived final
records), at the same effective correlation:

| | Independent | League total | Schedule |
|---|---|---|---|
| Winner log loss | 1.375 | 1.357 | **1.345** (better than league total in 3 of 4 seasons) |
| Pairwise order log loss | 0.518 | 0.518 | **0.517** (2 better, 1 worse, 1 tie) |
| 80% player ranges held, <15 / 15-30 / 30-50 / 50+ games | 88 / 87 / 84 / 77% | 88 / 87 / 83 / 77% | 88 / 87 / 84 / **79%** |

The gains are small but none of the measures got worse on average. The schedule version also needs no approximation
for who plays whom. Without the correlation calibration (strength-scale 0.25), the schedule model's player ranges were
too narrow late in the season (68% for an 80% range), so the calibration is part of the method.

**Roster correlation floor 0.25 (2026-11-08).** Leave-one-season-out on 2022-26 (fit on 3 seasons, score the 4th):
winner log loss 1.407 -> 1.386 overall, 1.608 -> 1.553 at 30-50 games, worst season 1.965 -> 1.869; 80% player
ranges held 87/86/73/74% -> 91/88/77/79% (<15 / 15-30 / 30-50 / 50-75 games). Better in the two upset seasons,
slightly worse in the other two. Wider settings (slower talent shrink, 0.35) scored the winner a little better
but made 80% ranges hold 87-96%; pulling odds toward equal odds was worse out of sample.
See `analysis/backtest_uncertainty.py`.

**Backfill (2026-11-08).** When the model changed (twice that day: day-1 correlation, then the 0.25 floor), every saved day of 2026-27 (Oct 19 - Nov 7) was recomputed with
`analysis/backfill_win_prob.R` so the Chance to Win and range charts show one model all season. Each day uses only
that day's team snapshot and history (no hindsight); those rows carry `model_version` "... (backfilled 2026-11-08)".
The team snapshot is taken in the morning while the saved row is the day's last run, so on a recomputed day the
odds can trail that night's games; re-running the old model this way reproduced its saved odds within 0.5 points on
average (2.4 at most).

Simulations are seeded by date so every run on a given day shows the same numbers. `win_prob`, `range_lo` and
`range_hi` (80% range) are saved to `standings_history.csv`, with `range_lo50`/`range_hi50` (50% range) and the
settings that produced them: `model_version` (`MODEL_VERSION`, bumped whenever the simulation changes),
`model_talent_sd`, `model_rho` and `model_rho_in_use`. These exist so this season's forecasts can be scored
out of sample at season end (how often the saved 80%/50% ranges held the final result, by model version).

The first Season Charts show each player's weighted average with its 80% likely range by day, and Chance to
Win over time, both from `standings_history.csv`. (An earlier version also drew a forward-looking cone of how
the range would narrow if projections held; it was removed because flat lines with a closing cone read as a
prediction of the final order.)

### Pre-Draft Mode
`draft_data` ships with all 30 teams but blank `player`, `skins_pick` and `draft_pick` values. Until every team
has a player and a W/L pick, the page renders a **Draft Board** instead of the standings: projected wins from
every source, the average, the better side (W if avg ≥ 41, else L) and that side's projected skins, plus who
drafted each team so far. In this mode `standings_history.csv` is not written; `team_vegas_history.csv`
(team-level, pick-independent) still is. Once all 30 picks are entered, the full dashboard turns on automatically.

### Critical: Hardcoded W/L Picks
The W/L pick for each team is **hardcoded** in the `draft_data` tibble and stored in `HARDCODED_PICKS`. This prevents any logic from inferring picks based on projections (which would be circular logic). The system verifies picks match the draft on every run.

---

## 📁 Repository Structure

```
/
├── index.qmd                      # Main Quarto document (source code)
├── index.html                     # Generated output (deployed to GitHub Pages)
├── standings_history.csv          # Player-level historical data (time series)
├── team_vegas_history.csv         # Team-level Vegas odds backfill data
├── .github/
│   └── workflows/
│       └── publish.yml            # GitHub Actions automation workflow
├── README.md                      # This comprehensive documentation
└── [diagnostic files]             # Optional: For troubleshooting
```

### Key Files Explained

#### index.qmd
- **Single-chunk design**: One massive R code chunk handles everything (scraping, processing, calculations, tables, charts)
- **cache=FALSE**: Ensures fresh data on every render
- **Self-contained HTML**: Output includes all CSS/JS inline for portability

#### standings_history.csv
- **Purpose**: Time series data for charts
- **Columns**: player, actual_skins, skins_pct, pct_projected, weighted_average, vegas_consensus, team_rankings, espn_bpi, cbs_sports, basketball_reference, projection_average, max_projection, date
- **Updates**: Every run before the day's first tip-off replaces the day's rows; once a game has started they stay, so each
  day holds the last numbers from before its games (the page's charts still draw today's point live). If no run landed
  before tip-off, the day's first run is kept. Oct 20 - Dec 30, 2026 was rebuilt this way from git history on Dec 31
  (`analysis/pregame_history.py`); `forecast_log.csv` still has every published run
- **Special**: Includes zero starting point (day before first games) for clean chart visualization

#### team_vegas_history.csv
- **Purpose**: Backfill missing Vegas odds for specific teams
- **Why needed**: Rotowire sometimes excludes teams from their API (especially MIL and SAC)
- **Columns**: team, vegas_proj_wins, date
- **Logic**: Stores projected WINS (not skins), then applies W/L picks later
- **Critical**: Only stores non-NA values to avoid pollution

---

## 🔄 Data Sources

### 1. ESPN Standings (Actual Results)
- **URLs**: ESPN's JSON standings feed `https://site.api.espn.com/apis/v2/sports/basketball/nba/standings?seasontype=2`
  and the page `https://www.espn.com/nba/standings/_/seasontype/2` (both regular season only)
- **Method**: both are read every render and the one with more games played wins. ESPN's CDN once served the
  GitHub runner a stale page (0-0 records hours after games ended, with no error), and a stale copy can only be
  missing games. The Actions log prints `ESPN standings: feed N team-games, page N team-games`.
- **Data Extracted**: Live wins and losses for all 30 teams
- **Frequency**: Every render (9x daily)
- **Reliability**: ⭐⭐⭐⭐⭐ (Highly stable)
- **Parsing**: 4 tables (East teams, East stats, West teams, West stats)

**Common Issues**:
- History rows are dated by the Chicago date (runners use UTC, which used to file evening games under tomorrow)
- ESPN sometimes uses abbreviated team names in the raw HTML
- The scraper handles this with regex cleaning and standardization

### 2. Vegas Odds (Rotowire)
- **URL**: `https://www.rotowire.com/betting/nba/tables/team-futures.php?future=Win%20Totals`
- **Action Network**: used Oct 24 - Dec 13, 2026, then dropped (stale lines); see Vegas Consensus above.
- **Method**: JSON API
- **Books Aggregated**: MGM, DraftKings, Caesars, BetRivers, HardRock, FanDuel, ESPNBet (7 total)
- **Processing Steps**:
  1. Extract win total lines and over/under odds from each book
  2. Adjust totals by ±0.5 based on which side has better odds
  3. Calculate composite projection (mean of 7 adjusted values)
  4. Store as projected WINS (converted to skins later using W/L picks)
- **Frequency**: Every render
- **Reliability**: ⭐⭐⭐ (Sometimes missing teams)
- **Note**: Vegas is tracked separately but NOT included in weighted average formula

**Common Issues**:
- **Missing Teams**: Rotowire sometimes excludes 2-4 teams (usually MIL, SAC)
- **Solution**: Historical backfill system with hardcoded fallback values
- **Season Changes**: Odds may disappear mid-season for eliminated teams

**Vegas Backfill Logic**:
```r
1. Check current scrape
2. If NA, check team_vegas_history.csv for most recent value
3. If no history, use hardcoded fallback (MIL: 47.25, SAC: 31.5)
4. Only save non-NA values to history to prevent pollution
```

### 3. TeamRankings Projections
- **URL**: `https://www.teamrankings.com/nba/projections/standings/`
- **Method**: HTML table scraping
- **Data Extracted**: Projected wins and losses
- **Frequency**: Every render
- **Reliability**: ⭐⭐⭐⭐⭐ (Very stable and accurate)
- **Weight in Formula**: 50% (highest weight due to proven accuracy)
- **Notes**: Combines East and West conference tables

### 4. ESPN BPI (Basketball Power Index)
- **URL**: `https://www.espn.com/nba/bpi/_/view/projections`
- **Method**: HTML table scraping
- **Data Extracted**: Overall projected W-L record
- **Frequency**: Every render
- **Reliability**: ⭐⭐⭐⭐ (Very stable)
- **Weight in Formula**: 34%
- **Format**: Combined W-L string (e.g., "52-30") that must be split

### 5. CBS Sports Projections
- **URL**: `https://www.cbssports.com/nba/standings/`
- **Method**: HTML table scraping
- **Data Extracted**: 2025 season win projections (column 16)
- **Processing**: Extracts from both Eastern and Western conference tables
- **Frequency**: Every render
- **Reliability**: ⭐⭐⭐⭐ (Stable)
- **Weight in Formula**: 16%
- **Notes**: Sometimes uses abbreviated team names (e.g., "Golden St.")

### 6. Basketball Reference (BB-Ref)
- **URL**: `https://www.basketball-reference.com/friv/playoff_prob.html`
- **Method**: HTML table scraping
- **Data Extracted**: Projected wins from playoff probability tables
- **Processing**: 
  - Extracts from separate Eastern and Western conference tables
  - Removes empty rows
  - Table structure requires special handling with `make.names()`
- **Frequency**: Every render
- **Reliability**: ⭐⭐⭐⭐ (Stable)
- **Note**: Tracked separately but NOT included in weighted average formula
- **Added**: November 2024 update

### 7. Opta / The Analyst (trial, 2026-27)
- **Page**: `https://theanalyst.com/nba-predictions` (the table is a JS widget, so the page itself has no data)
- **Method**: JSON feed the widget reads:
  `https://api.performfeeds.com/basketballdata/tournamentsimulations/1mjq6w6ezkxe611ykkj8rgz7f1?tmcl=b8hmq9h3fea4isg4f04r8ebkk&_fmt=json&_rt=c`
  (outlet key and `tmcl` season id come from the widget's `index.js`; the feed returns 403 without the widget's
  `Referer: https://dataviz.theanalyst.com/`). `tmcl` is the 2026/27 season and will need updating next season.
- **Data Extracted**: projected `Wins` for all 30 teams (full team names)
- **Note**: Shown everywhere BB-Ref is (standings row, rosters, chart, Max) and graded in Projection Accuracy,
  and in Source avg, but **NOT** in the weighted average. Candidate for next season's blend if it grades well.
- **Columns**: `opta` in `team_projection_history.csv` (projected wins) and `standings_history.csv` (player skins)

### 8. DARKO (trial, 2026-27)
- **Page**: `https://beta.darko.app/standings` (SvelteKit; the HTML only renders one conference)
- **Method**: `https://beta.darko.app/standings/__data.json`, which holds `eastStandings` and `westStandings` in
  SvelteKit's compact format (each object/array stores indices into one flat list; `darko_resolve` decodes it).
  Projected wins = `W`.
- **Columns**: `darko` in both history CSVs. Not in the weighted average.

### 9. Dunks & Threes (trial, 2026-27)
- **Page**: `https://dunksandthrees.com/playoff-probabilities` (server-rendered)
- **Method**: the table whose header includes "Win Totals"; column 1 = team abbreviation (same as `draft_data$abbr`),
  column 3 = average projected wins.
- **User agent**: since Nov 5, 2026 the site's nginx returns HTTP 403 to the bare `Mozilla/5.0` user agent (a common
  scraper signature), so the request sends `skins-standings/1.0 (+https://github.com/ejperez2/skins-standings)`.
  `robots.txt` only disallows `/api/`. The 2026-11-05 snapshot was taken while blocked; its `dnt` values were
  backfilled from the page that afternoon.
- **Columns**: `dnt` in both history CSVs (label "D&T" on the page). Not in the weighted average.

### 10. Crafted NBA (trial, 2026-27)
- **Page**: `https://craftednba.com/season-projections` (Nuxt; 50,000-simulation Monte Carlo, re-run daily ~4 AM Central)
- **Method**: JSON API `https://craftednba.com/api/team-projections` (no key or Referer needed); each entry in
  `data.team_projections` has `team_code` (same as `draft_data$abbr`) and `average_projected_wins` (one decimal).
  `?baseline=season-start` returns the preseason run; the API serves no other past runs.
- **Backfill**: the preseason run (Oct 20, 2026) was written into the 2026-10-20 rows of `team_projection_history.csv`
  and the latest run into 2026-10-27, so it is graded from opening night.
- **Columns**: `crafted` in both history CSVs (label "Crafted" on the page). Not in the weighted average.
- **GitHub is blocked**: Cloudflare answers GitHub Actions runners with a "Just a moment..." challenge (HTTP 403;
  browser headers don't help). A scheduled Claude Code session runs `fetch_crafted.py` daily at 5:30 AM Central
  (Crafted's run lands ~09:10 UTC, 4:10 AM CDT / 3:10 AM CST; the 6 AM page run takes the daily snapshot) and commits `crafted_latest.csv` (team, projected wins, Crafted run date) to `main`.
  `index.qmd` uses that file when its own fetch fails and the run is at most 2 days old. Crafted OK'd a once-daily
  scrape of its public projections for this page (email, Oct 27, 2026). Stop the scheduled task to turn this off.

### 11. bayesRatings (trial, added Dec 25, 2026)
- **Page**: `https://bayesratings.com/nba/futures/` (10,000 simulated seasons from its own team ratings, updated ~4:40 AM Central)
- **Method**: HTML table `table.futures`; the "Proj. W" cell's `data-v` attribute has the unrounded number.
- **Cup final**: the site counts the NBA Cup final as a win for Boston, so its projected wins total 1,231. The scraper
  takes that win off (`CUP_FINAL_WINNER`, update each season) as long as the total is above 1,230.5.
- **Access**: `robots.txt` allows general clients but disallows AI crawlers (ClaudeBot, GPTBot and others), so the page's
  own render fetches it; don't have an AI agent scrape the site or its `/archive/` of daily snapshots without its OK.
- **Columns**: `bayes` in both history CSVs, created by the first run that has it. Not in the weighted average.
- **Closest model**: `python3 analysis/bayes_similarity/compare.py` ranks the other sources by how closely they match it.

---

## 📐 Key Calculations

### 1. Actual Skins
```r
actual_skins = if_else(skins_pick == "W", actual_wins, actual_losses)
```
- Uses the **hardcoded** W/L pick from draft_data
- Never inferred from projections

### 2. Skins Percentage
```r
skins_pct = actual_skins / games_played
```
- Displayed as percentage (e.g., "76.5%")
- Zero if no games played yet

### 3. Global League Average
```r
league_skins_pct = total_league_skins / total_league_games
```
- **Critical**: Uses sum across ALL 30 teams (not average of 6 player averages)
- Prevents inflation from players with more games played
- Displayed in gray row at bottom of player summary table

### 4. % Projected (Pace-Based Projection)
```r
pct_projected = skins_pct × 82
```
- **Team level**: Extrapolates current pace to full 82-game season
- **Player level**: Sum of all 5 team projections (not pace × 82)
- Example: If a team is 10-2 (83.3%), % Projected = 68.3 skins

### 5. Weighted Average ⭐ UPDATED (2026-11-25: weights by fifth of the season)
`STAGE_WEIGHTS` near the top of `index.qmd` holds one row of Vegas / TR / ESPN / CBS weights per fifth of the season
(16.4 games per team each); `WEIGHTS` is set from it every run by league-average games played, blending linearly
between fifth midpoints. Sources missing for a team are re-weighted away.

| Fifth (games per team) | 0-16 | 16-33 | 33-49 | 49-66 | 66-82 |
|---|---|---|---|---|---|
| Vegas / TR / ESPN / CBS | 25/25/25/25 | 25/25/25/25 | 25/25/25/25 | 25/25/25/25 | 20/25/30/25 |

Fit by `analysis/stage_weights/fit_stage_weights.py` (writes `stage_weights.csv`; re-run when a season is added): per
fifth, weights that minimise the error of player projections against final skins in 2023-24, 2024-25 and 2025-26 (the
seasons with all four sources), shrunk toward equal weights by an amount chosen on held-out seasons. Held-out RMSE (skins):
free per-fifth fit 14.56, equal 12.96, old 40/20/20/20 13.11, shrunk fit 12.94. Free fits jump between seasons
(e.g. fifth 1: TR/ESPN 50/50; fifth 3: Vegas/CBS 45/50), and Vegas alone was the weakest source in fifths 1-2, so the
evidence does not support leaning on Vegas early. This season's first fifth agrees: no source beat the equal blend
(`analysis/stage_weights/first_fifth_2026.py`). The weights will move away from equal only if more seasons show a stable edge.

Until 2026-11-25 the blend was **Vegas 40%, TR 20%, ESPN 20%, CBS 20%**, chosen as below (2025-26 data, RMSE vs final results):

| Blend | Oct, 30 teams (wins) | Nov, 6 players (skins) |
|---|---|---|
| Old: TR 50 / ESPN 34 / CBS 16 | 9.72 | 17.06 |
| Equal V/TR/ESPN/CBS | 9.65 | 16.65 |
| **V 40 / TR 20 / ESPN 20 / CBS 20** | **9.62** | **16.63** |
| V 50 / CBS 50 (Nov grid best) | 9.58 | 16.24 |
| Vegas only | 9.58 | 16.87 |

A 5% grid search's November optimum (V 50 / CBS 50) did worse than every simple blend on held-out players
(20.1), i.e. it fit noise from only 6 players, so a simple Vegas-led blend was used instead. October team-level
data (Oct 11-25, Vegas/TR/ESPN) favored Vegas; every blend including Vegas beat the old formula in both months.
The Projection Accuracy section re-checks this on 2026-27 data as the season goes.

### 6. Projection Average
```r
projection_average = mean(vegas_consensus, team_rankings, espn_bpi, cbs_sports,
                         basketball_reference, opta, darko, dnt, crafted, bayes, kalshi)   # those with a value
```
- Shown as "Source avg": simple mean of every listed source (11 since Dec 27, 2026, 10 since Dec 25, 9 before; Vegas, TR, ESPN and CBS only
  until Oct 27, 2026, when it was widened and `standings_history.csv` was recomputed to match)
- Treats each source equally
- Provides alternative to weighted approach

### 7. Max Projection ⭐ NEW
```r
max_projection = pmax(weighted_average, vegas_consensus, tr_skins, 
                     espn_skins, cbs_skins, br_skins, na.rm = TRUE)
```
- Takes the **highest** projection from any source for each team
- Represents the "best case scenario" if the most optimistic model is correct
- Useful for identifying potential upside
- Summed by player to show maximum possible outcome

### 8. Season Completion
```r
season_completion_pct = (total_games_played / 2460) × 100
```
- Total possible games: 30 teams × 82 games = 2,460
- Displayed at top of page below timestamp

---

## 📊 Display Tables and Charts

The page is laid out phone-first and matches the Daily Matchups page (dark `darkly` theme, the same `sk-*` CSS
tokens and nav). Every section is emitted as raw HTML from an R chunk; the styles sit in a `<style>` block at the
top of `index.qmd` and the page behaviour in a `<script>` block at the bottom. Sections, top to bottom:

1. **Header**: nav with the **"I'm" picker**, last-updated time and a season-completion progress bar. The picker
   is stored in `localStorage` under `skinsMe`, the same key Daily Matchups uses, so picking yourself on either page
   highlights you on both (your column, card, roster and teams).
2. **How it works** (folded): the rules, historical skins %, the weighted-average weights, and how chance to win
   is simulated.
3. **Standings**: one table with players across (leader first) and rows for Skins, Skins %, Skins % projection
   (skins % × 82 per team, summed), then projected final skins from each source (Weighted avg, Vegas, TR, ESPN,
   CBS, BB-Ref, Source avg, Max). Best value in each row is bold; the league-average column hides on narrow phones.
4. **Season charts**: one interactive chart (tap or hover for values) drawn in the browser from
   `standings_history.csv`, which is embedded as JSON (`#sk-data`). Tabs: **Projection** (default; a dropdown
   switches between the weighted average with its 80% range band, each source, Max and Skins % projection),
   **Race** (gap to the league average, or total skins), **Skins %** and **To win**.
5. **Chance to win**: an always-visible caveat that the model is built on one season (2025-26) of data and should
   be expected to be inaccurate, then a bar splitting the title odds, then one card per player with chance to win, projection and
   the 50% / 80% likely range on a shared scale.
6. **Rosters**: tabs for one player at a time (opens on your roster, else the leader). Each team shows skins-misses,
   skins % projection (green/red vs the weighted average) and projected skins; tap a team for every source.
7. **All 30 teams** (folded, with draft order from `draft_pick`; sortable by tapping a header) and **Projection accuracy** (folded).
8. **NBA standings** (folded, last on the page): the real league table (not skins). Pick a projection (default: average of
   all sources; or any single source / the weighted average) to see current W-L, projected W-L, conference seed, NBA rank,
   seed and projected-wins range across sources, playoff / play-in / lottery status
   East/West filter; sortable; the projection list is ordered by accuracy (lowest average miss first). Built in the browser from an embedded JSON (`#sk-nba-data`).

Standings table: a Skins / Skins % toggle shows each projected value as the share of a player's 820 games it implies.
Chart y axes are fixed: Projection 410-610 skins, Skins % 50-80% (values outside are clipped). Projection accuracy
is graded once teams average 5 games since the projection (`MIN_GAMES`), published Nov 10, 2026.

Player colors are Paul Tol's vibrant hues lightened for the dark background (checked for color-blind separation
and contrast):
```r
Eristeo:  #3E97D6 (Blue)
Brian:    #E26A54 (Red)
Adam:     #22A794 (Teal)
```

---

## ⚙️ Automation System

### GitHub Actions Workflow

**File**: `.github/workflows/publish.yml`

**Triggers**:
1. **Push to main branch**: Immediate render on code changes
2. **Manual dispatch**: Button in Actions tab for on-demand renders
3. **Scheduled cron jobs**: every 30 min; the `gate` job publishes only when a slot is due (see Update Schedule above; the table below is the 2025-26 schedule)

### Schedule (Central Time → UTC)

The workflow runs at times when NBA games are likely to have updates:

| Central Time | UTC Time | Reasoning |
|--------------|----------|-----------|
| 6:00 AM | 12:00 UTC | Morning update |
| 8:00 AM | 14:00 UTC | Pre-work check |
| 12:00 PM | 18:00 UTC | Lunch update |
| 4:00 PM | 22:00 UTC | Early games starting |
| 8:00 PM | 02:00 UTC (next day) | Peak game time |
| 9:00 PM | 03:00 UTC | Mid-game update |
| 10:00 PM | 04:00 UTC | Late game update |
| 11:00 PM | 05:00 UTC | Final games |
| 12:00 AM | 06:00 UTC | Midnight wrap-up |

**Cron Syntax Notes**:
- Times are in UTC (GitHub Actions default)
- Central Time = UTC - 5 hours (CST) or UTC - 6 hours (CDT)
- Schedule accounts for CDT offset used in comments

### Workflow Steps

```yaml
1. Checkout repository (actions/checkout@v7)
2. Skip apt Recommends (APT::Install-Recommends "false")
3. Restore apt package cache (actions/cache/restore@v6 -> ~/apt-debs)
4. Seed apt with cached packages (copy .debs into /var/cache/apt/archives)
5. Set up R (r-lib/actions/setup-r@v2, latest version; 15-minute step timeout)
6. Set up Quarto (quarto-dev/quarto-actions/setup@v2)
7. Install system libraries + R packages (r-lib/actions/setup-r-dependencies@v2:
   rmarkdown, knitr, pacman, httr, jsonlite, rvest, dplyr, tidyr,
   kableExtra, tibble, stringr, ggplot2, scales)
8. Collect + save apt package cache (actions/cache/save@v6, only when the .deb set changed)
9. Render Quarto document (quarto render index.qmd)
10. Commit history CSVs (standings_history.csv, team_vegas_history.csv, team_projection_history.csv)
    - Uses [skip ci] tag to prevent infinite loops
11. Deploy to GitHub Pages (peaceiris/actions-gh-pages@v4)
```

All actions run on Node 24 (Node 20 is deprecated on GitHub runners). The job has a 30-minute timeout.

**Apt package cache**: every run needs ~90 MB of Ubuntu packages (setup-r's tools plus the `-dev` libraries the
R packages link against). On Nov 5, 2026 the Azure Ubuntu mirror slowed to ~10-40 KB/s and two runs hit the
15-minute Set up R timeout. Now the `.deb`s are kept in an Actions cache (`apt-debs-Linux-X64-<hash>`) and
copied into apt's archive directory before setup; apt only downloads packages whose version changed
(a normal run logs `Need to get 0 B/57.2 MB`). After installs, `apt-get autoclean` drops outdated versions and a
new cache is saved only if the file list changed. Skipping Recommends cuts setup-r's `devscripts` install from
175 packages to the required ones.

**Key Permissions**:
```yaml
permissions:
  contents: write  # Needed for: 
                   # 1. Pushing to gh-pages branch
                   # 2. Committing history CSV updates
```

**Important**: The workflow commits BOTH CSV files back to main branch to preserve historical data across renders.

---

## 🏗️ Technical Architecture

### Data Flow Diagram

```
1. SCRAPE (6 sources + ESPN standings)
   ↓
2. STANDARDIZE (team names across all sources)
   ↓
3. VEGAS BACKFILL (handle missing Rotowire data)
   ↓
4. CREATE all_teams (ensure all 30 teams present)
   ↓
5. JOIN (combine all sources + hardcoded W/L picks)
   ↓
6. CALCULATE (apply W/L picks to get skins for each source)
   ↓
7. WEIGHTED AVERAGE (50% TR + 34% ESPN + 16% CBS)
   ↓
8. MAX PROJECTION (best-case scenario from all sources)
   ↓
9. AGGREGATE (sum by player)
   ↓
10. HISTORICAL TRACKING (append to CSV files)
   ↓
11. GENERATE TABLES & CHARTS
   ↓
12. OUTPUT (self-contained HTML)
```

### Critical Design Decisions

#### 1. Single-Chunk Architecture
**Why**: Ensures all variables are in scope for debugging
- **Pros**: Easy to trace data flow, simple debugging
- **Cons**: Large chunk can be slow to render
- **Alternative considered**: Separate chunks with caching (rejected due to stale data risk)

#### 2. Hardcoded W/L Picks (HARDCODED_PICKS)
**Why**: Prevent circular logic where projections influence pick assignment
- Created once from draft_data
- Joined LAST in the pipeline to overwrite any vestigial code
- Verified on every run with warning if mismatch detected

#### 3. Vegas Backfill System
**Why**: Rotowire API frequently excludes 2-4 teams
- Three-tier fallback: Current scrape → Historical data → Hardcoded values
- Only saves non-NA values to prevent history pollution
- Stores projected WINS (not skins) to avoid pick-dependent storage

#### 4. Team Name Standardization
**Why**: Each source uses different naming conventions
- Centralized `standardize_team_names()` function
- Applied to ALL sources before joins
- Handles variations like:
  - "LA Clippers" vs "Los Angeles Clippers"
  - "Golden St." vs "Golden State Warriors"
  - "Okla City" vs "Oklahoma City Thunder"

#### 5. Historical Zero Starting Point
**Why**: Charts look better with a defined start
- Adds one row per player with 0 values
- Date set to day before first games (October 21, 2024)
- Only added if not already present (prevents duplicates)

#### 6. League Average Calculation
**Why**: Simple player average inflates with different game counts
```r
# CORRECT (global average):
league_avg = sum(all_team_skins) / sum(all_team_games)

# WRONG (inflated average):
league_avg = mean(player_skins_pct)  # Players with more games dominate
```

#### 7. Optimized Weighted Average Formula ⭐ NEW
**Why**: Use empirically-validated weights from previous season
- Analyzed 2023-24 November projections for accuracy
- Found 50/34/16 split (TR/ESPN/CBS) was most accurate
- Removed Vegas (betting-influenced) and BB-Ref (early-season inaccuracy)
- Footnote on dashboard explains the formula's basis

---

## 🔧 Troubleshooting Guide

### Diagnostic Workflow

If something breaks, follow this systematic approach:

#### Step 1: Identify the Symptom
- [ ] Workflow failing to run?
- [ ] Render succeeding but tables show NA?
- [ ] Specific teams missing data?
- [ ] Historical charts not updating?
- [ ] Projections seem wrong?
- [ ] Weighted average calculation incorrect?

#### Step 2: Check GitHub Actions Log
1. Go to repository → Actions tab
2. Click the failing workflow run
3. Expand each step to find errors
4. Look for:
   - R package installation failures
   - Network errors during scraping
   - Quarto rendering errors
   - CSV commit failures

#### Step 3: Test Locally
```bash
# Render locally to see full error messages
quarto render index.qmd

# Or with preview (auto-refresh)
quarto preview index.qmd --no-browse
```

#### Step 4: Create Diagnostic File
See "Common Issues" section for diagnostic QMD templates

### Log Interpretation

**Network Errors**:
```
Error in curl::curl_fetch_memory(url, handle = handle) : 
  Could not resolve host: www.rotowire.com
```
→ **Solution**: Temporary network issue or domain blocked. Check network_configuration in workflow.

**Scraping Errors**:
```
Error: Can't find column `vegas_proj_wins` in `.data`.
```
→ **Solution**: Source website changed structure. Check HTML selectors.

**Rendering Errors**:
```
Error: object 'today' not found
```
→ **Solution**: Variable defined after it's used. Check code order.

**Date/Time Errors**:
```
Error in as.Date.numeric(vegas_proj_wins) : 
  'origin' must be supplied
```
→ **Solution**: Date column not properly converted. Add `as.Date()` after reading CSV.

---

## 🚨 Common Issues and Solutions

### Issue 1: Missing Vegas Data for Specific Teams

**Symptoms**:
- Table shows "NA" for Vegas Consensus column
- Usually affects Milwaukee Bucks and/or Sacramento Kings
- Other teams show values correctly

**Root Cause**: 
Rotowire API excludes certain teams from their futures endpoint, particularly:
1. Teams with very high/low win totals that sportsbooks aren't actively taking bets on
2. Teams during certain times of season (playoffs, offseason)

**Diagnosis**:
```r
# Check if team is in raw scrape
df_vegas %>% 
  filter(grepl("Milwaukee|Sacramento", name, ignore.case = TRUE)) %>%
  nrow()
# Should return 2, but returns 0 if teams missing
```

**Solution** (already implemented in latest code):
1. **Historical backfill**: System checks `team_vegas_history.csv` for most recent value
2. **Hardcoded fallback**: If no history, uses `vegas_fallback` (empty for 2026-27; the 2025-26 MIL/SAC values were removed)
3. **Prevent pollution**: Only non-NA values saved to history

**Manual Override** (if needed):
Edit hardcoded fallback in index.qmd:
```r
vegas_fallback <- tibble(
  team = c("Milwaukee Bucks", "Sacramento Kings", "Other Team"),
  vegas_proj_wins = c(47.25, 31.5, 45.0)
)
```

### Issue 2: Historical Data Not Updating

**Symptoms**:
- Charts show old data (lines stop at previous date)
- standings_history.csv not being updated in repository

**Root Cause**:
Git commit step in workflow failing, usually due to:
1. No changes detected (`git diff --quiet` returns true)
2. Merge conflict in CSV file
3. Permissions issue

**Diagnosis**:
Check Actions log for:
```
nothing to commit, working tree clean
```

**Solutions**:

**If no changes detected**:
- This is normal if data hasn't changed
- Verify by checking if actual games have been played

**If commit failing**:
```yaml
# Check workflow has correct permissions
permissions:
  contents: write
```

**If merge conflicts**:
```bash
# Locally resolve conflicts
git pull origin main
# Manually merge standings_history.csv
git add standings_history.csv team_vegas_history.csv
git commit -m "Resolve history merge conflict"
git push
```

**Nuclear option** (destructive):
```bash
# Delete history files and let them rebuild
git rm standings_history.csv team_vegas_history.csv
git commit -m "Reset history files"
git push
```
Note: This loses ALL historical data!

### Issue 3: BB-Ref Scraping Failure

**Symptoms**:
- BB-Ref column shows NA for all teams
- Error message about Basketball Reference table structure

**Root Cause**:
Basketball Reference updates their table structure occasionally

**Diagnosis**:
Check if table structure changed:
```r
url_br <- "https://www.basketball-reference.com/friv/playoff_prob.html"
page <- read_html(url_br)
tables <- page %>% html_table()

# Check table structure
lapply(tables, names)  # Should show column names
```

**Solutions**:

**If column names changed**:
Update the column selection in index.qmd:
```r
eastern_conf_br <- tables_br[[1]]
names(eastern_conf_br) <- make.names(names(eastern_conf_br), unique = TRUE)
eastern_conf_br <- eastern_conf_br %>%
  slice(-1) %>%
  select(2, 3) %>%  # Adjust these indices if columns moved
  setNames(c("team_br", "br_proj_w"))
```

**If table indices changed**:
Basketball Reference may add/remove tables. Check:
```r
length(tables)  # Should be at least 2
```
Update `tables_br[[1]]` and `tables_br[[2]]` if needed.

**Note**: Since BB-Ref is not in the weighted average, failures here only affect the BB-Ref column and chart, not the primary projections.

### Issue 4: Team Name Mismatches

**Symptoms**:
- Specific teams show NA across all projection columns
- Same teams have data in actual standings
- Affects 1-2 teams only

**Root Cause**:
Source website changed team name format, breaking the standardization function

**Diagnosis**:
```r
# Check what names are coming from each source
df_skins %>% select(team) %>% arrange(team)  # Vegas
tr_cleaned %>% select(team) %>% arrange(team)  # TeamRankings
espn_cleaned %>% select(team) %>% arrange(team)  # ESPN BPI
# Look for naming differences
```

**Solution**:
Update `standardize_team_names()` function:
```r
standardize_team_names <- function(df, team_col) {
  df %>%
    mutate(
      !!sym(team_col) := case_when(
        grepl("New Pattern|Old Pattern", !!sym(team_col), ignore.case = TRUE) ~ "Standardized Name",
        # Add new pattern matching rules here
        TRUE ~ !!sym(team_col)
      )
    )
}
```

### Issue 5: Workflow Running Too Frequently

**Symptoms**:
- GitHub Actions shows many workflow runs
- Hitting rate limits or usage quotas

**Root Cause**:
Missing `[skip ci]` tag in commit messages, causing infinite loops

**Solution**:
Verify commit step includes skip tag:
```yaml
- name: Commit standings history
  run: |
    git config --local user.email "github-actions[bot]@users.noreply.github.com"
    git config --local user.name "github-actions[bot]"
    for f in standings_history.csv team_vegas_history.csv team_projection_history.csv; do
      if [ -f "$f" ]; then git add "$f"; fi
    done
    git diff --staged --quiet || git commit -m "Update standings history [skip ci]"
    git push
```

The `[skip ci]` tag tells GitHub Actions to ignore this commit. Only staged changes are checked: the render
leaves unrelated unstaged changes (the tracked `index.html` is deleted), and checking the whole working tree
made `git commit` run with nothing staged and exit 1 whenever the CSVs hadn't changed.

### Issue 5b: Set up R Times Out / Runs Are Slow

**Symptoms**: `The action 'Set up R' has timed out after 15 minutes`, or Set up R / Install R Dependencies taking
minutes instead of seconds; the log shows apt `Get:` lines crawling from `azure.archive.ubuntu.com`.

**Root Cause**: a slow Ubuntu mirror or degraded runner (Nov 5, 2026). Even `actions/checkout` may take minutes.

**Solution**: re-run the failed job. The apt package cache (see Workflow Steps) normally makes the mirror
irrelevant; if the log shows a non-zero `Need to get` on every run, check that the Restore/Save apt package cache
steps ran and that the cache hasn't been evicted (Actions → Caches).

### Issue 5c: A Source Shows Blank for Today

**Symptoms**: one source's column is blank in the table and today is missing from its chart line.

**Diagnosis**: search the Render step log for `scraping failed` (e.g. `Dunks & Threes scraping failed: Forbidden
(HTTP 403)`). Check the site from outside GitHub with `curl -A "<user agent>" <url>` and look at its `robots.txt`.

**Notes**: `standings_history.csv` replaces today's rows on every run before the day's first game, so the table recovers on the next successful
run. `team_projection_history.csv` takes one snapshot per day (first run at/after 5 AM Central), so a snapshot taken
while a source was failing keeps `NA` for that day until it is backfilled by hand.

### Issue 6: Self-Contained HTML Too Large

**Symptoms**:
- index.html file size > 10 MB
- Slow to load in browser
- Git warnings about large files

**Root Cause**:
- Too many data points in charts (historical data accumulating)
- Base64-encoded images in output

**Solutions**:

**Limit historical data in charts**:
```r
# Only show last 60 days
recent_history <- history %>%
  filter(date >= today - 60)

# Use for all charts
ggplot(recent_history, ...)
```

**Reduce chart size**:
```r
# In chart code blocks, adjust dimensions
{r chart-name, fig.width=10, fig.height=5}  # Smaller than default 12x6
```

**Alternative**: Switch to non-self-contained HTML
```yaml
format: 
  html:
    self-contained: false  # Creates separate files for resources
```
Note: Requires deploying additional files to GitHub Pages.

### Issue 7: Calculations Seem Wrong

**Symptoms**:
- Weighted average doesn't match manual calculation
- Projection average wildly different from individual sources
- Skins % seems incorrect

**Diagnosis Checklist**:
- [ ] Are W/L picks applied correctly?
  ```r
  # Verify picks match draft
  HARDCODED_PICKS %>% 
    left_join(df_final_projections, by = "team") %>%
    filter(skins_pick != skins_pick_hardcoded)
  ```

- [ ] Is weighted average using correct formula (50/34/16)?
  ```r
  # Check the formula in the code
  df_final_projections %>%
    mutate(
      manual_calc = (tr_skins * 0.5) + (espn_skins * 0.34) + (cbs_skins * 0.16)
    ) %>%
    filter(abs(weighted_average - manual_calc) > 0.01)
  ```

- [ ] Are projections in WINS when they should be SKINS?
  ```r
  # All projection columns should be converted to skins:
  vegas_consensus = if_else(skins_pick == "W", vegas_proj_wins, 82 - vegas_proj_wins)
  ```

**Common Mistakes**:
1. **Forgetting to apply W/L picks**: Projections should be converted to skins
2. **Using wrong average**: Player % Projected is SUM of teams, not average
3. **League average inflation**: Must use global calculation, not mean of players
4. **Incorrect weights**: Should be 50/34/16, not old formula

### Issue 8: Charts Not Showing All Players

**Symptoms**:
- One or more players missing from time series charts
- Other players display correctly

**Root Cause**:
Historical data missing for that player, often due to:
1. Player name typo in history file
2. History file corrupted
3. Zero starting point not added for that player

**Diagnosis**:
```r
# Check history file
history <- read.csv("standings_history.csv")
unique(history$player)  # Should show all 6 players
```

**Solution**:
Manually add missing player rows to history:
```r
# Add to standings_history.csv
missing_player_rows <- tibble(
  player = "Missing Player Name",
  actual_skins = 0,
  skins_pct = 0,
  pct_projected = 0,
  weighted_average = NA,
  vegas_consensus = NA,
  team_rankings = NA,
  espn_bpi = NA,
  cbs_sports = NA,
  basketball_reference = NA,
  projection_average = NA,
  max_projection = NA,
  date = as.Date("2024-10-21")  # Day before first games
)
```

### Issue 9: Max Projection Column Missing ⭐ NEW

**Symptoms**:
- Historical data loaded but max_projection shows as NA
- Charts for max projection fail to render
- Old history file without max_projection column

**Root Cause**:
Updating from v2.1.0 to v2.2.0 without max_projection column in historical data

**Solution** (already implemented in code):
```r
# Code automatically adds column if missing
if(!"max_projection" %in% names(history)) {
  history$max_projection <- NA
}
```

If issues persist, manually add column to standings_history.csv or delete file to rebuild.

---

## 🛠️ Maintenance

### Regular Tasks

#### Weekly
- [ ] Verify all 9 scheduled runs executed successfully
- [ ] Spot-check tables for obvious errors (NA values, wrong sums)
- [ ] Monitor workflow run time (should be < 5 minutes)
- [ ] Verify weighted average formula is producing expected results

#### Monthly
- [ ] Review and clean up old workflow runs (optional)
- [ ] Check that historical CSV files are growing appropriately
- [ ] Verify all projection sources still working
- [ ] Compare weighted average accuracy to individual sources

#### Season Changes
- [ ] Update draft_data for new season
- [ ] Reset historical CSV files
- [ ] Update cron schedule if needed for playoff times
- [ ] Archive previous season's data
- [ ] Re-evaluate weighted average formula based on past season's accuracy

### Updating Draft Data

When the draft changes (new season, different teams, etc.):

1. **Update draft_data tibble** in index.qmd (around line 30):
```r
draft_data <- tribble(
  ~team, ~player, ~abbr, ~skins_pick, ~draft_pick,
  "Team Name", "Player Name", "ABR", "W", 1,
  # ... 30 rows total
)
```

2. **Verify HARDCODED_PICKS creation** (happens automatically from draft_data)

3. **Update colorblind_colors** if player names changed (near the top of `index.qmd`):
```r
colorblind_colors <- c(
  "Player1" = "#3E97D6",
  "Player2" = "#E26A54",
  # ...
)
```

4. **Archive historical files** (recommended for new season):
```bash
mkdir -p archive/<season> && git mv standings_history.csv team_vegas_history.csv archive/<season>/
```

5. **Update all_teams** if league expands/contracts:
```r
all_teams <- tibble(
  team = c("30 team names here")
)
```

### Modifying Projection Weights

To adjust the weighted average formula:

1. **Find weighted_average calculation** in index.qmd (around line 390):
```r
weighted_average = (tr_skins × 0.50) + (espn_skins × 0.34) + (cbs_skins × 0.16)
```

2. **Ensure weights sum to 1.0**:
```r
# Current: 0.50 + 0.34 + 0.16 = 1.0
```

3. **Update footnote** explaining the formula (around line 540):
```r
cat("<p style='font-size: 13px;'>November Weighted Avg: TR XX%, ESPN XX%, CBS XX% (Explanation)</p>")
```

4. **Test locally** before pushing

5. **Document reasoning** in README and commit message

**Historical Formulas for Reference**:
- v2.1.0: 20% Vegas, 30% TR, 20% ESPN, 10% CBS, 20% BB-Ref (with/without Vegas fallback)
- v2.2.0: 50% TR, 34% ESPN, 16% CBS (optimized for November based on 2023-24 data)

### Changing Update Schedule

To modify when the workflow runs:

1. **Edit .github/workflows/publish.yml**

2. **Update cron expressions**:
```yaml
- cron: '0 12 * * *'  # 6am Central (12:00 UTC)
```

Format: `minute hour day month weekday`
- Use [Crontab Guru](https://crontab.guru/) for help
- Remember UTC conversion (Central + 6 hours for CDT)

3. **Common schedules**:
```yaml
- cron: '0 */2 * * *'     # Every 2 hours
- cron: '0 0 * * *'       # Daily at midnight UTC
- cron: '0 0 * * 1'       # Weekly on Monday
- cron: '0 1,13 * * *'    # Twice daily (1am, 1pm UTC)
```

4. **Testing**: Use manual dispatch button to test changes

### Adding New Projection Sources

To add a 7th projection source:

1. **Add scraping code** after existing sources:
```r
# G: Scrape New Source
url_new <- "https://example.com/projections"
webpage_new <- read_html(url_new)
new_proj <- webpage_new %>% html_table() %>% .[[1]]
new_cleaned <- new_proj %>%
  select(team_new = 1, new_proj_w = 2) %>%
  mutate(new_proj_w = as.numeric(new_proj_w))
```

2. **Standardize team names**:
```r
new_proj <- new_proj %>% standardize_team_names("team")
```

3. **Add to df_final_projections join**:
```r
df_final_projections <- all_teams %>%
  # ... existing joins
  left_join(new_proj, by = "team") %>%
```

4. **Convert to skins**:
```r
mutate(
  new_skins = if_else(skins_pick == "W", new_proj_w, 82 - new_proj_w),
```

5. **Decide if including in weighted_average**:
```r
# If including, adjust weights to sum to 1.0:
weighted_average = (tr_skins × 0.40) + (espn_skins × 0.27) + 
                   (cbs_skins × 0.13) + (new_skins × 0.20)
```

6. **Add column to all tables**:
- player_scores summarise()
- standings_table select()
- team_projections_table select()

7. **Add column to historical tracking**:
```r
current_standings <- player_scores %>%
  select(
    # ... existing columns
    new_source = `New Source`,
```

8. **Create chart** for new source (copy existing chart and modify)

9. **Update README** with new source details and rationale for weight

---

## 💻 Development Tips

### Local Development Setup

1. **Install R** (latest version from CRAN)

2. **Install Quarto** (https://quarto.org/docs/get-started/)

3. **Install R packages**:
```r
install.packages(c('rmarkdown', 'knitr', 'pacman', 'httr', 'jsonlite', 
                   'rvest', 'dplyr', 'tidyr', 'kableExtra', 'tibble', 
                   'stringr', 'ggplot2', 'scales'))
```

4. **Clone repository**:
```bash
git clone https://github.com/yourusername/nba-skins-tracker.git
cd nba-skins-tracker
```

5. **Render document**:
```bash
quarto render index.qmd
```

6. **Preview with auto-refresh** (recommended):
```bash
quarto preview index.qmd --no-browse
```
Opens at http://localhost:4200 and auto-reloads on save

### Debugging Workflow

#### Enable Verbose Output
Add to code blocks:
```r
options(warn = 1)  # Show warnings immediately
message("Checkpoint: Loaded Vegas data")
print(summary(df_vegas))
```

#### Test Individual Sections
Comment out later sections and run just the scraping:
```r
# Test Vegas scraping only
df_vegas <- fromJSON(...) %>% as_tibble()
print(df_vegas)
# [Comment out everything after this]
```

#### Use tryCatch for Scraping
Wrap scraping in error handlers:
```r
df_vegas <- tryCatch({
  # Scraping code
}, error = function(e) {
  message("Vegas scraping failed: ", e$message)
  # Return empty tibble with correct structure
  tibble(team = character(), vegas_proj_wins = numeric())
})
```

#### Test Weighted Average Formula
Create test cases to verify calculations:
```r
# Test case
test_data <- tibble(
  tr_skins = 50,
  espn_skins = 34,
  cbs_skins = 16
)

test_data %>%
  mutate(
    weighted_avg = (tr_skins * 0.5) + (espn_skins * 0.34) + (cbs_skins * 0.16)
  )
# Should equal: 25 + 11.56 + 2.56 = 39.12
```

### Best Practices

#### Code Organization
- Keep scraping code in order: ESPN → Vegas → TeamRankings → BPI → CBS → BB-Ref
- Standardize team names immediately after scraping
- Handle missing data early (before joins)
- Apply W/L picks late (after all joins)
- Calculate weighted average after all projections converted to skins

#### Error Handling
- Use `tryCatch()` for all external API calls
- Provide fallback values for failed scrapes
- Log errors to console with `message()` or `warning()`
- Never let single source failure crash entire render

#### Performance Optimization
- Scraping is the bottleneck (network I/O)
- Consider parallel scraping for multiple sources (advanced)
- Historical CSVs grow slowly (not a concern until 1000+ rows)
- Self-contained HTML is large but acceptable (<10 MB)

#### Git Workflow
```bash
# Standard development cycle
git checkout -b feature/my-change
# Make changes to index.qmd
quarto render index.qmd  # Test locally
git add index.qmd
git commit -m "Descriptive message"
git push origin feature/my-change
# Create pull request
# After merge, workflow auto-runs
```

#### Testing Before Push
```bash
# Render locally to verify no errors
quarto render index.qmd

# Check output file exists and looks correct
open index.html  # macOS
xdg-open index.html  # Linux
start index.html  # Windows

# Verify CSV files updated (if appropriate)
git diff standings_history.csv
git diff team_vegas_history.csv

# Verify weighted average formula
# Check that 0.5 + 0.34 + 0.16 = 1.0
```

### Common Development Mistakes

1. **Forgetting to update both CSV files**
   - If you add a column to player_scores, update historical tracking too

2. **Not testing with missing data**
   - Simulate missing Vegas data by commenting out scrape
   - Verify backfill logic works

3. **Breaking team name standardization**
   - Always use standardize_team_names() function
   - Test with all 30 teams

4. **Circular logic in calculations**
   - Never use projections to determine W/L picks
   - HARDCODED_PICKS is source of truth

5. **Off-by-one errors in table indices**
   - BB-Ref tables start at index 1, not 0
   - Some sources need slice(-1) to remove header

6. **Date/timezone confusion**
   - GitHub Actions uses UTC
   - Local development may use different timezone
   - Always use `Sys.Date()` not `Sys.time()`

7. **Incorrect weight sums**
   - Weighted average weights must sum to exactly 1.0
   - Double-check: 0.50 + 0.34 + 0.16 = 1.00 ✓

---

## 📞 Support

### Quick Reference

- **Workflow not running?** → Check `.github/workflows/publish.yml` and Actions tab
- **Tables show NA?** → Check scraping errors in Actions log
- **Vegas missing for MIL/SAC?** → Historical backfill should handle this automatically
- **Charts not updating?** → Verify CSV commit step in workflow succeeded
- **Website not updating?** → Check GitHub Pages deployment in Actions
- **Code won't render locally?** → Check R package versions match workflow
- **Weighted average seems off?** → Verify 50/34/16 formula and that it equals 1.0
- **Max projection missing?** → Check if max_projection column exists in history file

### Resources

- **Quarto Documentation**: https://quarto.org/docs/
- **GitHub Actions Docs**: https://docs.github.com/en/actions
- **dplyr Reference**: https://dplyr.tidyverse.org/
- **ggplot2 Documentation**: https://ggplot2.tidyverse.org/
- **R for Data Science** (free book): https://r4ds.had.co.nz/
- **Skins Game Explanation**: https://bdubcodes.net/posts/the-nba-skins-game

### Getting Help

1. **Check this README first** (especially Troubleshooting section)
2. **Review GitHub Actions logs** for specific error messages
3. **Create diagnostic file** using provided templates
4. **Test locally** to isolate issue (workflow vs code)
5. **Check source websites** (did they change structure?)
6. **Verify formula calculations** (weighted average, max projection, etc.)

---

## 📄 License

This is a personal fantasy league tracker. Feel free to fork and adapt for your own league!

---

## 🤝 Contributing

This is a personal project, but if you find bugs or have suggestions:
1. Open an issue describing the problem
2. Include relevant diagnostic information
3. Suggest a fix if you have one

Pull requests welcome for bug fixes and enhancements!

---

## 📝 Version History

### v2.2.0 (November 2024) - Current Version ⭐
- ✅ **Optimized weighted average formula**: Changed to 50% TR, 34% ESPN, 16% CBS
  - Based on 2023-24 November projection accuracy analysis
  - Removed Vegas and BB-Ref from weighted calculation (still tracked separately)
  - Footnote explains formula basis on dashboard
- ✅ **Added Max Projection feature**: 
  - New column showing best-case scenario from all sources
  - New chart tracking max projections over time
  - Useful for identifying potential upside
- ✅ **Enhanced historical tracking**: Added max_projection column to CSV
- ✅ **Updated documentation**: Complete README overhaul reflecting current formula
- ✅ **Added Skins Game explanation**: Hyperlinked description on dashboard

### v3.0.0 (October 2026) - Three-player league
- ✅ League changed to 3 players (Eristeo, Brian, Adam) × 10 teams each; `PLAYERS` config drives everything
- ✅ Draft data reset to blanks for the October 18, 2026 draft; pre-draft Draft Board mode
- ✅ 2025-26 history archived to `archive/2025-26/`; stale Vegas fallback values removed
- ✅ Historical benchmarks shown ×2 for 10-team rosters and 2025-26 added
- ✅ Chart Y-axes auto-scale; workflow tolerates missing history files

### v3.1.0 (November 5, 2026) - Workflow reliability
- ✅ Apt package cache plus skipped Recommends, so a slow Ubuntu mirror can't time out Set up R
- ✅ Commit step no longer errors when no history CSV changed
- ✅ Dunks & Threes fetched with a project user agent (the bare `Mozilla/5.0` started getting HTTP 403); 2026-11-05 D&T snapshot backfilled
- ✅ Actions moved to Node 24: `actions/checkout@v7`, `actions/cache/restore@v6` / `save@v6`

### v2.1.0 (November 2024)
- ✅ Added Basketball Reference projections (6th source)
- ✅ Updated weighted average formula (with Vegas/BB-Ref)
- ✅ Fixed Vegas backfill issue with hardcoded fallbacks
- ✅ Prevented NA pollution in team_vegas_history.csv
- ✅ Shortened "Basketball Reference" to "BB-Ref" in tables
- ✅ Adjusted BB-Ref chart Y-axis to start at 200

### v2.0.0 (November 2024)
- ✅ Complete rewrite of Vegas backfill system
- ✅ Restructured code for better maintainability
- ✅ Enhanced historical tracking
- ✅ Improved error handling for missing data

### v1.0.0 (October 2024)
- ✅ Initial release
- ✅ 5 projection sources (Vegas, TeamRankings, ESPN, CBS)
- ✅ Automated GitHub Actions workflow
- ✅ Historical tracking and charts
- ✅ Self-contained HTML output

---

**Current Season**: 2026-27 NBA Season  
**Last Major Update**: November 2024 (v2.2.0)  
**Maintained by**: League Commissioner  
**Repository**: [Your GitHub URL Here]  
**Live Site**: [Your GitHub Pages URL Here]

---

## 🔄 What's New in v2.2.0

### Key Changes:

1. **Formula Optimization**: Weighted average now uses empirically-validated 50/34/16 split
2. **Max Projection**: Track best-case scenarios across all sources
3. **Enhanced Transparency**: Dashboard explains formula methodology
4. **Improved Documentation**: README fully updated to match current implementation

### Migration Notes:

If updating from v2.1.0:
- Historical data automatically updated with max_projection column
- Old weighted average formula deprecated
- No manual intervention required - code handles migration automatically
