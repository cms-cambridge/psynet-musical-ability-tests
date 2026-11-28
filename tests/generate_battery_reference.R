# Run at the Python repository root with paths to the pinned MPT, CA-BAT and PIAT R checkouts.
# Read the R sources directly so a mistake in the Python bank export cannot validate itself.
stopifnot(as.character(packageVersion("catR")) == "3.17",
          as.character(packageVersion("psychTestRCAT")) == "1.6.2")
paths <- setNames(commandArgs(trailingOnly = TRUE), c("mpt", "cabat", "piat"))
set.seed(9471)
rows <- list()
for (test in names(paths)) {
  root <- paths[[test]]
  if (test == "piat") {
    bank <- read.csv(file.path(root, "inst/item-bank.csv"))
    bank$answer <- bank$ProbeAcc
    bank$Filename <- paste0(bank$Filename, ".mp4")
  } else {
    bank <- get(load(file.path(root, "data/item_bank.rda")))
  }
  filename <- switch(test, mpt = "file", cabat = "file_name", piat = "Filename")
  par <- as.matrix(bank[c("discrimination", "difficulty", "guessing", "inattention")])
  for (pattern in c("correct", "wrong", "mixed", "alternating")) {
    n <- if (test == "mpt") 30L else 25L
    constrained <- test == "piat" || pattern %in% c("wrong", "mixed")
    fixed <- test == "cabat" && pattern %in% c("wrong", "alternating")
    opt <- psychTestRCAT::adapt_test_options(
      avoid_duplicates = switch(test, mpt = "song", cabat = "track_name", piat = NULL),
      eligible_first_items = if (fixed) c(23L, 24L) else NULL,
      constrain_answers = constrained)
    state <- psychTestRCAT:::new_state(n, constrained, bank)
    theta <- 0
    ids <- x <- integer()
    for (i in seq_len(n)) {
      mask <- psychTestRCAT:::get_allowed_items(state, bank, opt)
      draw <- catR::nextItem(par, theta = theta, out = if (length(ids)) ids,
                             nAvailable = as.numeric(mask), criterion = "bOpt", maxItems = Inf)
      available <- setdiff(which(mask), ids)
      distance <- abs(par[available, "difficulty"] - theta)
      ties <- available[distance == min(distance)]
      stopifnot(draw$item %in% ties)
      id <- draw$item
      ids <- c(ids, id)
      state$results.by_item <- data.frame(item_id = ids)
      x <- c(x, switch(pattern, correct = 1L, wrong = 0L,
                       mixed = as.integer(i %% 3 != 0), alternating = i %% 2))
      items <- par[ids, , drop = FALSE]
      row <- list(instrument = test, pattern = pattern, num = i, id = id,
                  filename = bank[[filename]][id], answer = bank$answer[id],
                  required = if (constrained) state$correct_answers[i] else NA_integer_,
                  fixed = fixed, candidates = paste(ties, collapse = " "), score = tail(x, 1))
      for (method in c("ML", "BM", "EAP", "WL")) {
        key <- paste0("ability_", method)
        value <- catR::thetaEst(items, x, method = method)
        row[[key]] <- value
        row[[paste0(key, "_sem")]] <- catR::semTheta(value, items, method = method)
        if (method == "EAP")
          row$ability_EAP_posterior_sd <- catR::semTheta(value, items, x, method = method)
      }
      theta <- row$ability_BM
      rows[[length(rows) + 1]] <- as.data.frame(row)
    }
  }
}
write.csv(do.call(rbind, rows), "tests/battery_reference.csv", row.names = FALSE, na = "")
