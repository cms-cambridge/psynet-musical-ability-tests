# Import the original research materials. Supply MPT, CA-BAT and PIAT source paths
# at the revisions listed in the README. Run from the Python package root.
paths <- setNames(commandArgs(trailingOnly = TRUE), c("mpt", "cabat", "piat"))
for (test in names(paths)) {
  root <- paths[[test]]
  if (test == "piat") {
    bank <- read.csv(file.path(root, "inst/item-bank.csv"), stringsAsFactors = FALSE)
    bank$id <- seq_len(nrow(bank))
    bank$answer <- bank$ProbeAcc
    bank$Filename <- paste0(bank$Filename, ".mp4")
  } else {
    bank <- get(load(file.path(root, "data/item_bank.rda")))
  }
  name <- paste0(test, "_dict")
  dict <- get(load(file.path(root, "data", paste0(name, ".rda"))))
  target <- file.path("musical_tests", "data", test)
  write.csv(bank, paste0(target, ".csv"), row.names = FALSE, na = "", fileEncoding = "UTF-8")
  write.csv(dict$as.data.frame(), paste0(target, "-text.csv"), row.names = FALSE,
            na = "", fileEncoding = "UTF-8")
}
