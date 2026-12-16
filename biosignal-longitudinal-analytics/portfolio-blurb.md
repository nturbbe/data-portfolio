# Biosignal Longitudinal Analytics — portfolio blurb

**SIDE PROJECT — SYNTHETIC DATA ONLY. Not work experience, not real
patient data.**

A longitudinal biosignal project built on Mia Chiu's real NSF
background in R time-series neural modeling: 40 fictional subjects
with three planned visits each, 10-minute 1 Hz heart-rate / SpO2
waveforms, and deliberate data-quality problems — spikes, dropouts,
flatlines, and duplicated timestamps — to validate against. The
Python pipeline filters and resamples the signals, extracts 30-second
epoch features (including an RMSSD-like variability measure), and
applies range, jump, gap, duplicate, and flatline checks; an R script
computes per-subject visit completeness and a mixed-model-ready tidy
table, with the equivalent validation executed in Python because R
was not installed in the build environment. dbt models on DuckDB turn
the cleaned data into cohort-epoch, subject-longitudinal, and
signal-quality marts.

Measured on the 2026-11-30 run: 112 of 120 planned visits completed
(93.33%), 67,200 clean samples in 2,240 epochs, 96.6% good-quality
samples, 13/13 pytest tests passed, and a dbt build of 55/55 with 44
data-quality tests passing. No MATLAB is claimed; no real patient
data was used.
