# Run from the repository root with the original MDT 2.9.2 checkout.
stopifnot(as.character(packageVersion("catR")) == "3.17")
root <- commandArgs(trailingOnly = TRUE)
stopifnot(length(root) == 1, read.dcf(file.path(root, "DESCRIPTION"))[1, "Version"] == "2.9.2")
load(file.path(root, "data", "item_bank.rda"))
bank <- item_bank
stopifnot(all(bank$answer == bank$oddity))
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
    distance <- abs(bank$difficulty - theta)
    candidates <- which(ok & distance == min(distance[ok]))
    stopifnot(pick$item %in% candidates)
    ids <- c(ids, pick$item)
    x <- c(x, switch(pattern, correct = 1L, wrong = 0L, mixed = as.integer(i %% 3 != 0),
                     alternating = i %% 2))
    items <- par[ids, , drop = FALSE]
    row <- list(pattern = pattern, trial = i, id = pick$item, score = tail(x,1),
                answer = bank$answer[pick$item], filename = bank$file_name[pick$item],
                candidates = paste(candidates, collapse = " "))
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
