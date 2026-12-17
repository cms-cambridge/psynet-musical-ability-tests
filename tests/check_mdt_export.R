# Verify a PsyNet bot export using the original MDT 2.9.2 bank and catR 3.17.
# Run with the database/ directory and the MDT R checkout as arguments.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 2, as.character(packageVersion("catR")) == "3.17",
          read.dcf(file.path(args[2], "DESCRIPTION"))[1, "Version"] == "2.9.2")
load(file.path(args[2], "data", "item_bank.rda"))
stopifnot(all(item_bank$id == seq_len(nrow(item_bank))))
params <- as.matrix(item_bank[c("discrimination", "difficulty", "guessing", "inattention")])
methods <- c("ML", "BM", "WL", "EAP")
decode <- function(text) jsonlite::parse_json(text, simplifyVector = FALSE)
number <- function(x) is.numeric(x) && length(x) == 1L && is.finite(x)
close_to <- function(actual, expected) {
  # Match test_catR_reference_histories, including relative error for large SEMs.
  stopifnot(number(actual), abs(actual - expected) <= 6e-5 + 6e-5 * abs(expected))
}

read_table <- function(name) read.csv(file.path(args[1], paste0(name, ".csv")),
                                     colClasses = "character", na.strings = NULL)
trials <- read_table("trial")
visits <- read_table("module_state")
people <- read_table("participant")
visits <- subset(visits, module_id == "MDT" & failed == "False")
# The last answer saves both results before the participant leaves the exit page.
# A finished visit without a result must still fail validation.
visits$result <- lapply(visits$vars, function(x) decode(x)[["result"]])
visits <- visits[visits$finished == "True" | !vapply(visits$result, is.null, logical(1)), ]
stopifnot(nrow(visits) > 0)

for (i in seq_len(nrow(visits))) {
  visit <- visits[i, ]
  result <- visit$result[[1]]
  final <- result[["estimator"]]
  rows <- subset(trials, module_state_id == visit$id & complete == "True" & failed == "False")
  rows <- rows[order(as.integer(rows$id)), ]
  stopifnot(is.character(final), length(final) == 1L, final %in% methods,
            number(result[["num_items"]]), nrow(rows) == result$num_items, nrow(rows) > 0)
  ids <- scores <- integer()
  for (j in seq_len(nrow(rows))) {
    d <- decode(rows$definition[j])
    stopifnot(number(d[["id"]]), d$id %in% item_bank$id,
              number(d[["num"]]), d$num == j,
              number(d[["length"]]), d$length == nrow(rows),
              identical(d[["final_estimator"]], final))
    item <- item_bank[d$id, ]
    answer <- decode(rows$answer[j])
    stopifnot(is.character(answer), length(answer) == 1L, answer %in% c("1", "2", "3"))
    correct <- as.integer(as.integer(answer) == item$answer)
    stopifnot(number(d[["oddity"]]), d$oddity == item$answer,
              identical(d[["file_name"]], as.character(item$file_name)),
              identical(d[["in_key"]], item$in_key), as.numeric(rows$score[j]) == correct,
              !item$original_melody %in% item_bank$original_melody[ids])
    ids <- c(ids, d$id)
    scores <- c(scores, correct)
    estimates <- decode(rows$vars[j])[["estimates"]]
    items <- params[ids, , drop = FALSE]
    for (method in methods) {
      key <- paste0("ability_", method)
      theta <- catR::thetaEst(items, scores, method = method)
      sem <- catR::semTheta(theta, items, method = method)
      close_to(estimates[[key]], theta)
      close_to(estimates[[paste0(key, "_sem")]], sem)
      if (method == "EAP") {
        close_to(estimates$ability_EAP_posterior_sd,
                 catR::semTheta(theta, items, scores, method = method))
      }
    }
  }
  theta <- catR::thetaEst(items, scores, method = final)
  close_to(result[["ability"]], theta)
  close_to(result[["ability_sem"]], catR::semTheta(theta, items, method = final))
  runs <- as.integer(visits$run_index[visits$participant_id == visit$participant_id])
  if (as.integer(visit$run_index) == max(runs)) {
    person <- people$vars[people$id == visit$participant_id]
    stopifnot(length(person) == 1L)
    latest <- decode(person)[["MDT"]]
    stopifnot(identical(latest, result))
  }
  message("Verified MDT visit ", visit$id, " (", nrow(rows), " scored items).")
}
