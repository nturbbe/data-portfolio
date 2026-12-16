# Longitudinal validation & summaries in R — biosignal side project
#
# STATUS: NOT EXECUTED IN THIS ENVIRONMENT.
# R is not installed in the environment where this project was built
# (verified 2026-11-30: `which R` / `which Rscript` return nothing).
# This script is a portfolio artifact showing the R longitudinal-data
# work; do NOT present it as having been run here. The equivalent
# validation was executed in Python (scripts/process_signals.py) and
# covered by pytest (tests/) and dbt tests — see README.md for the
# real, measured results.
#
# To run (requires base R only — no extra packages):
#   Rscript R/longitudinal_validation.R
# from the project root. It reads data/raw/*.csv and
# data/processed/epochs.csv and writes:
#   outputs/r_longitudinal_summary.csv  (per-subject, per-visit means)
#   outputs/r_visit_completeness.csv    (per-subject visit completeness)
#   outputs/r_mixed_model_ready.csv     (tidy long table, one row per
#                                        subject x visit, ready for a
#                                        mixed-effects model, e.g.
#                                        lme4::lmer(mean_hr_bpm ~ study_day
#                                        + study_arm + (1 | subject_id)))
#
# Data are SYNTHETIC (seed 42). No real patient data, no PHI:
# subject IDs are SUBJ-001..SUBJ-040 and time is study_day (0/90/180),
# not calendar dates.

args <- commandArgs(trailingOnly = TRUE)
root <- if (length(args) > 0) args[1] else "."

subjects <- read.csv(file.path(root, "data/raw/subjects.csv"))
visits   <- read.csv(file.path(root, "data/raw/visits.csv"))
sessions <- read.csv(file.path(root, "data/raw/sessions.csv"))
epochs   <- read.csv(file.path(root, "data/processed/epochs.csv"))

stopifnot(
  all(c("subject_id", "study_arm") %in% names(subjects)),
  all(c("visit_id", "subject_id", "visit_number", "study_day",
        "visit_status") %in% names(visits)),
  all(c("session_id", "visit_id", "subject_id") %in% names(sessions)),
  all(c("session_id", "mean_hr_bpm", "rmssd_bpm",
        "mean_spo2_pct", "pct_good") %in% names(epochs))
)

## --- Per-subject visit completeness (longitudinal retention) ----------
n_planned <- 3L
completeness <- aggregate(
  visit_status ~ subject_id, data = visits,
  FUN = function(x) sum(x == "completed")
)
names(completeness)[2] <- "n_completed"
completeness$completeness_pct <- round(100 * completeness$n_completed / n_planned, 1)
completeness <- merge(completeness, subjects, by = "subject_id")
stopifnot(all(completeness$completeness_pct <= 100))

## --- Per-subject, per-visit epoch summaries ---------------------------
epoch_visit <- merge(
  epochs, sessions[, c("session_id", "visit_id", "subject_id")],
  by = "session_id"
)
epoch_visit <- merge(
  epoch_visit, visits[, c("visit_id", "visit_number", "study_day")],
  by = "visit_id"
)
per_visit <- aggregate(
  cbind(mean_hr_bpm, rmssd_bpm, mean_spo2_pct, pct_good) ~ subject_id + visit_number + study_day,
  data = epoch_visit, FUN = mean, na.rm = TRUE
)
per_visit <- merge(per_visit, subjects[, c("subject_id", "study_arm")], by = "subject_id")
per_visit <- per_visit[order(per_visit$subject_id, per_visit$visit_number), ]
stopifnot(all(per_visit$mean_hr_bpm > 30 & per_visit$mean_hr_bpm < 200))
stopifnot(all(per_visit$pct_good >= 0 & per_visit$pct_good <= 1))

## --- Mixed-model-ready tidy table -------------------------------------
## One row per subject x completed visit, with the longitudinal
## predictors a mixed model needs: study_day (time), study_arm,
## and the per-visit signal summaries as outcomes/covariates.
mixed_ready <- per_visit[, c(
  "subject_id", "study_arm", "visit_number", "study_day",
  "mean_hr_bpm", "rmssd_bpm", "mean_spo2_pct", "pct_good"
)]
mixed_ready <- mixed_ready[order(mixed_ready$subject_id, mixed_ready$study_day), ]

## --- Write outputs ------------------------------------------------------
dir.create(file.path(root, "outputs"), showWarnings = FALSE, recursive = TRUE)
write.csv(per_visit, file.path(root, "outputs/r_longitudinal_summary.csv"), row.names = FALSE)
write.csv(completeness, file.path(root, "outputs/r_visit_completeness.csv"), row.names = FALSE)
write.csv(mixed_ready, file.path(root, "outputs/r_mixed_model_ready.csv"), row.names = FALSE)

cat(sprintf("subjects: %d\n", nrow(subjects)))
cat(sprintf("visits completed: %d / %d (%.1f%%)\n",
            sum(visits$visit_status == "completed"), nrow(visits),
            100 * mean(visits$visit_status == "completed")))
cat(sprintf("subjects with all 3 visits: %d / %d\n",
            sum(completeness$n_completed == 3), nrow(completeness)))
cat(sprintf("mixed-model-ready rows: %d\n", nrow(mixed_ready)))
cat("Wrote outputs/r_longitudinal_summary.csv, outputs/r_visit_completeness.csv, outputs/r_mixed_model_ready.csv\n")
