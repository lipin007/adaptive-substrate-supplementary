# Supplementary Material: "What Does an Adaptive Substrate Maximize? Power, Fidelity, and the Dissolution of Extremal Principles in a Controllable Decay–Threshold System"

This supplement accompanies the manuscript submitted to BioSystems. All
reported values in the manuscript are produced by the files deposited here
and were re-verified against them (original release 2026-09-07; extended
release v2, including the multi-seed, fidelity-axis and cap-sensitivity
batches, re-verified 2026-12-27).

## Contents

- `et_rerun_data.json` — the finding sweep (Section 3.1/3.2, Fig 1 & Fig 3):
  eight elimination-threshold settings, 20,000 steps each (deterministic,
  seed 42), with per-point steady-state temperature T*, metabolic power P
  (birth+freeze rate per step), concept counts, and the temperature-law fit
  (T* = -2.69 theta + 0.838, R^2 = 0.985).
- `snap_theta_<theta>.tsv` — terminal-state activity snapshots for the same
  eight sweep points (columns: concept, normalized activity, flag,
  frozen). `snap_theta_0.05.tsv` is the production default (Section 2, ET2);
  `snap_5000_theta005.tsv` is the 5,000-step snapshot of 302 concepts used
  as the rate-distortion source (Section 3.2, Fig 2; H(X) = 7.850 bits).
- `rd_verify_ba.py` — Blahut–Arimoto evaluation of the true rate-distortion
  lower bound R*(D) under error-rate distortion, and the threshold-
  compression operating points (top-k retention) compared against it. This
  is the code behind the bound-gap numbers of Section 3.2 (Table: gap from
  0.033 bit at 99% retention to 0.68 bit at 40%).
- `major1_prod_gap.py` — measures the information cost of the production
  default's actual frozen set (Section 3.2, "The operating point, measured
  directly"): 5000-step snapshot gap 0.680 bit (8.7% of H), 20,000-step
  steady state gap 0.772 bit (9.0% of H), and the near-optimality of the
  harvest choice (+0.001 bit vs a same-size activity-optimal top-k).
- `make_figs_et_v7.py` — reproduces the original six figure panels from the
  data files above (usage: `ET_DATA_DIR=<directory> python3 make_figs_et_v7.py`).
- `make_fig_tstar_multi.py` — reproduces the multi-seed temperature-law figure
  (Fig. 4 with bootstrap 95% error bars) from `b5_results.csv` (usage:
  `python3 make_fig_tstar_multi.py`).

## Reproducing the measurements

All runs are deterministic with fixed seeds (finding sweep: seed 42).
The phenomena reported in the manuscript — the temperature law, the
self-consistent R(D) form with its measured gap to the true bound, the
non-extremal power profile at the operating point, and the empirical
regularities of Section 4 — follow from the three operations stated in
Section 2.1 of the manuscript (observation-triggered activity increase,
exponential decay on a finite timescale, threshold/lifetime freezing with
negative-feedback regulation) and are reproducible by any implementation of
those operations. The analysis scripts here are pure algorithms: they read
the deposited data and need no simulation code.

The production parameters used for these runs are released in full in the
author's research repository (decay half-life H = 425 steps, freeze threshold
theta = 0.05 in the production runs), with no deliberate redaction; consistent
with the verifiability-not-recipe principle of Section 2.1, any implementation
of the three operations reproduces the reported numbers.

## Reading the data

`et_rerun_data.json` contains, per sweep point: theta, steady-state
temperature T*, metabolic power P, concept-library size, births, erasures,
and frozen count. The `temperature_law` block gives the least-squares fit
(slope, intercept, R^2) and Spearman correlation reported in Section 3.1.
Each `snap_theta_*.tsv` line is: concept label, normalized activity,
observation flag, frozen flag (1 = frozen). Activity is normalized to unit
total across the library, so `snap_5000_theta005.tsv` (302 concepts) serves
directly as the source distribution p(x) for the rate-distortion analysis.

## Version 2 additions (2026-12-27)

- `b5_extract.py`, `b5_stats.py`, `b5_results.csv` — the five-seed,
  thirteen-theta multi-seed batch (T* law mean fit and bootstrap CIs,
  four-event turnover counts, the 0.15-0.30 break region, paired power
  check); `B5_批任务书_20261226.md`, `B5_统计报告_20261227.md` are the
  pre-registration document and the statistics report.
- `b3_analyze2.py`, `b3c_analyze.py`, `b3c_gate.py`, `b3_trans/`,
  `b3c_runs/` — the fidelity-axis pre-registered replication (claims-axis
  reading of §6.1); `B3_批任务书_20261227.md`, `B3C_批任务书_20261227.md`.
- `b6_analyze.py`, `b6_caps/` — the production-cap sensitivity batch
  (caps 50/80/99/100%); `B6_批任务书_20261227.md`.
- `hx_check.py` — entropy H(X) check for both snapshots (7.850 / 8.571 bits).
- `experiments/et_rebuild_20260910/`, `data/et_rebuild_20260910/` — the
  ET5/ET6/ET7 rebuild scripts, terminal-state trajectories and run logs
  (paths as cited in the manuscript's Data Availability).

## Figure rebuild and baseline checks (referee-requested)

- 'b7b12_checks/fig1_redraw.py' - rebuilds the T*-law figure from the multi-seed sweep (means +- 95% bootstrap CI, break-region shading).
- 'b7b12_checks/b8_b10_offline.py', 'b8b_b10a_fix.py' - selection baselines (random / frequency / top-k), boundary-hazard audit, activity-statistic invariance, and the birth/elimination bookkeeping checks described in the Methods.
- 'b7b12_checks/b11_analysis.py' - external-trace transfer check (selection gap and persistence-count band) on the Wikimedia 2007 CDN trace (public: cacheMon/cache_dataset on AWS Open Data, cache_dataset_txt/2007_wiki/, 1% sample).
- 'b7b12_checks/RESULTS.md' - measured outputs of the above.
