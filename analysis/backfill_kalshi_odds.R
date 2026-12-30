# One-off (2026-12-28): fill standings_history.csv's win_prob_kalshi for every saved day, using the "Kalshi" run in index.qmd
# (Best guess settings, each team's projected wins from the kalshi column of team_projection_history.csv).
# Rerun 2026-12-30 when the view took on Kalshi's full range of outcomes: quotes for each day come from
# analysis/model_clusters/kalshi_quotes_backfill.csv.gz (Oct 20 - Dec 26) and kalshi_wins_history.csv (from Dec 27).
# Replaces backfill_ignore_hot.R, whose view was retired the same day; days without Kalshi numbers stay NA.
# Days run in parallel (4 cores; 2 simulations per day), about 5 minutes in all. forecast_log.csv is not touched.
# Usage: Rscript analysis/backfill_kalshi_odds.R [--write]
suppressMessages({library(dplyr); library(tidyr); library(tibble)})
write_out <- "--write" %in% commandArgs(TRUE)
L <- readLines("index.qmd")
grab <- function(from, to) { a <- grep(from, L, fixed = TRUE)[1]; b <- grep(to, L, fixed = TRUE); b <- b[b > a][1]; L[a:(b - 1)] }
eval(parse(text = grab("draft_data <- tribble(", "draft_complete <-")))
eval(parse(text = L[grep("^(PLAYERS|TEAMS_PER_PLAYER|SEASON_START|TALENT_SD_2526|ROSTER_RHO_2526|ROSTER_RHO_FLOOR|TALENT_SD_HIST|ROSTER_RHO_BEST|REFIT_MAX_WEIGHT|RHO_REFIT_MAX_WEIGHT|MODEL_VERSION|LEAGUE_WINS|N_SIMS) <-", L)]))
eval(parse(text = grab("MODEL_VERSION <-", "LEAGUE_WINS <-")))
draft_complete <- TRUE
eval(parse(text = grab("talent_fade <- function(left) {", "MODEL_VERSION <-")))
eval(parse(text = grab("HOME_EDGE <- 0.22", "nba_schedule <- tryCatch(")))
nba_schedule <- fetch_nba_schedule() %>%
  filter(!status %in% c("STATUS_POSTPONED", "STATUS_CANCELED", "STATUS_SUSPENDED", "STATUS_FORFEIT"))
eval(parse(text = grab("KALSHI_MAX_SPREAD <- 25", "kalshi_median <- function")))
eval(parse(text = grab("kalshi_curve <- function", "kalshi_wins_evs <- safe_scrape")))
quotes <- bind_rows(read.csv("analysis/model_clusters/kalshi_quotes_backfill.csv.gz"),
                    read.csv("kalshi_wins_history.csv") %>% select(date, team, line, bid, ask))
refit <- grab("talent_sd_now <- TALENT_SD_2526", "# Remaining schedule from ESPN")
sim <- grab("uncertainty <- NULL", "# --- Step 6")
caut <- grep('  # "Cautious" (Chance to Win toggle', sim, fixed = TRUE)
caut_end <- grep("summarise(proj = sum(if_else(skins_pick == \"W\", proj_w, 82 - proj_w)), .groups = \"drop\"), by = \"player\")", sim, fixed = TRUE)
caut_end <- caut_end[caut_end > caut][1]
stopifnot(length(caut) == 1, !is.na(caut_end))
sim <- c(sim[seq_len(caut - 1)], "  uncertainty_cautious <- NULL   # not needed here", sim[(caut_end + 1):length(sim)])
hist_all <- read.csv("team_projection_history.csv", stringsAsFactors = FALSE) %>% mutate(date = as.Date(date))
sh <- read.csv("standings_history.csv", stringsAsFactors = FALSE) %>% mutate(date = as.Date(date))
days <- sort(unique(sh$date[!is.na(sh$win_prob)]))
one_day <- function(today) {
  proj_history <- hist_all %>% filter(date <= today)
  snap <- proj_history %>% filter(date == today)
  if (nrow(snap) != 30) { cat(as.character(today), "no 30-team snapshot, skipped\n"); return(NULL) }
  df_final_projections <- snap %>% inner_join(draft_data %>% select(team, skins_pick), by = "team") %>%
    transmute(team, skins_pick, actual_wins = wins, actual_losses = losses,
              weighted_average = if_else(skins_pick == "W", weighted, 82 - weighted), vegas_proj_wins = vegas, kalshi_proj_w = kalshi)
  player_scores <- tibble(player = PLAYERS)
  kalshi_quotes_used <- quotes %>% filter(date == as.character(today)) %>% select(-date) %>% kalshi_steady(today)   # saved quotes start Dec 27, so earlier days are read as they are
  remaining_games <- nba_schedule %>% filter(date_et >= today)
  eval(parse(text = refit)); eval(parse(text = sim))
  if (is.null(uncertainty_kalshi)) return(NULL)
  uncertainty_kalshi %>% transmute(player, date = today, v = win_prob, main = uncertainty$win_prob[match(player, uncertainty$player)])
}
res <- parallel::mclapply(days, function(d) tryCatch(one_day(d), error = function(e) conditionMessage(e)), mc.cores = 4)
bad <- vapply(res, is.character, TRUE)
if (any(bad)) stop("failed days: ", paste(days[bad], unlist(res[bad]), collapse = "; "))
new <- bind_rows(res)
print(new %>% left_join(sh %>% select(player, date, best = win_prob_best), by = c("player", "date")) %>%   # main = rerun of the headline
        mutate(across(c(v, main, best), ~ round(.x, 3))) %>%
        pivot_wider(names_from = player, values_from = c(v, main, best)) %>% as.data.frame())
if (write_out) {
  if (!"win_prob_kalshi" %in% names(sh)) sh$win_prob_kalshi <- NA_real_
  idx <- match(paste(sh$player, sh$date), paste(new$player, new$date))
  sh$win_prob_kalshi[!is.na(idx)] <- round(new$v[idx[!is.na(idx)]], 3)
  write.csv(sh, "standings_history.csv", row.names = FALSE)
  cat("wrote standings_history.csv\n")
}
