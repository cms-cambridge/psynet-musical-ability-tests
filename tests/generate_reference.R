# Run from the repository root using catR 3.17. Uses no participant data.
stopifnot(as.character(packageVersion("catR")) == "3.17")
bank <- read.csv("musical_tests/data/mdt.csv")
par <- as.matrix(bank[c("discrimination", "difficulty", "guessing", "inattention")])
stopifnot(all(bank$id == seq_len(nrow(bank))))
set.seed(2738)
rows <- list()
for (pattern in c("correct", "wrong", "mixed", "alternating")) {
  ids <- integer()
  x <- integer()
  theta <- 0
  for (i in 1:20) {
    ok <- !bank$original_melody %in% bank$original_melody[ids]
    if (i == 1) ok <- ok & bank$item_index == 1
    pick <- catR::nextItem(par, theta = theta, out = if(length(ids)) ids,
                           criterion = "bOpt", nAvailable = as.numeric(ok), maxItems = Inf)
    ids <- c(ids, pick$item)
    x <- c(x, switch(pattern, correct = 1L, wrong = 0L, mixed = as.integer(i %% 3 != 0),
                     alternating = i %% 2))
    items <- par[ids, , drop = FALSE]
    row <- list(pattern = pattern, trial = i, id = pick$item, score = tail(x,1))
    for (m in c("ML", "BM", "EAP", "WL")) {
      value <- catR::thetaEst(items, x, method = m)
      key <- paste0("ability_", m)
      row[[key]] <- value
      row[[paste0(key, "_sem")]] <- catR::semTheta(value, items, method = m)
      if (m == "EAP") row$ability_EAP_posterior_sd <- catR::semTheta(value, items, x, method = m)
    }
    theta <- row$ability_BM
    rows[[length(rows)+1]] <- as.data.frame(row)
  }
}
write.csv(do.call(rbind, rows), "tests/mdt_reference.csv", row.names = FALSE)

# Vary all four parameters independently. MDT itself has a fixed guessing rate.
par <- matrix(c(.65, -1.2, .15, .96, 1.8, .7, .4, .88, 1.1, .1, 0, 1,
                2.2, -2, .25, .92, .85, 1.5, .05, .99), ncol=4, byrow=TRUE)
x <- c(1,0,1,1,0)
ref <- data.frame(method = c("ML", "BM", "EAP", "WL"))
ref$theta <- sapply(ref$method, function(m) catR::thetaEst(par, x, method=m))
ref$sem <- mapply(function(t,m) catR::semTheta(t, par, method=m), ref$theta, ref$method)
write.csv(ref, "tests/four_parameter_reference.csv", row.names=FALSE)
