# Verify a PsyNet bot export using the original MDT 2.9.2 bank and catR 3.17.
# Run with the database/ directory and the MDT R checkout as arguments.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 2, as.character(packageVersion("catR")) == "3.17")
load(file.path(args[2], "data", "item_bank.rda"))
params <- as.matrix(item_bank[c("discrimination", "difficulty", "guessing", "inattention")])
read_table <- function(name) read.csv(file.path(args[1], paste0(name, ".csv")),
                                     colClasses = "character", na.strings = NULL)
trials <- read_table("trial")
visits <- read_table("module_state")
people <- read_table("participant")
visits <- subset(visits, module_id == "MDT" & finished == "True" & failed == "False")
stopifnot(nrow(visits) > 0)
close_to <- function(actual, expected) {
  stopifnot(is.numeric(actual), length(actual) == 1, abs(actual - expected) < 6e-5)
}

for (i in seq_len(nrow(visits))) {
  visit <- visits[i, ]
  result <- jsonlite::fromJSON(visit$vars)$result
  rows <- subset(trials, module_state_id == visit$id & complete == "True" & failed == "False")
  rows <- rows[order(as.integer(rows$id)), ]
  stopifnot(nrow(rows) == result$num_items, nrow(rows) > 0)
  ids <- scores <- integer()
  for (j in seq_len(nrow(rows))) {
    d <- jsonlite::fromJSON(rows$definition[j])
    item <- item_bank[d$id, ]
    answer <- as.integer(jsonlite::fromJSON(rows$answer[j]))
    correct <- as.integer(answer == item$answer)
    stopifnot(d$num == j, d$oddity == item$answer, d$file_name == item$file_name,
              identical(d$in_key, item$in_key), as.numeric(rows$score[j]) == correct,
              !item$original_melody %in% item_bank$original_melody[ids])
    ids <- c(ids, d$id)
    scores <- c(scores, correct)
    estimates <- jsonlite::fromJSON(rows$vars[j])$estimates
    items <- params[ids, , drop = FALSE]
    for (method in c("ML", "BM", "WL", "EAP")) {
      key <- paste0("ability_", method)
      theta <- catR::thetaEst(items, scores, method = method)
      sem <- catR::semTheta(theta, items, method = method)
      close_to(estimates[[key]], theta)
      close_to(estimates[[paste0(key, "_sem")]], sem)
      if (method == "EAP") {
        close_to(estimates$ability_EAP_posterior_sd,
                 catR::semTheta(theta, items, scores, method = method))
      }
      if (j == nrow(rows) && method == d$final_estimator) {
        stopifnot(result$estimator == method)
        close_to(result$ability, theta)
        close_to(result$ability_sem, sem)
      }
    }
  }
  runs <- as.integer(visits$run_index[visits$participant_id == visit$participant_id])
  if (as.integer(visit$run_index) == max(runs)) {
    latest <- jsonlite::fromJSON(people$vars[people$id == visit$participant_id])$MDT
    stopifnot(identical(latest, result))
  }
  message("Verified MDT visit ", visit$id, " (", nrow(rows), " scored items).")
}
