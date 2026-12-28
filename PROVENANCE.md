# PROVENANCE：论文数字溯源表（et_paper_draft_v02.md v0.5，2026-12-27）

> 数字纪律形式化：每个数字 → 证据文件 → 分析脚本 → 复现命令。数据根：原始跑批在 ET_thermodynamics_HUB/04_实验数据与重跑资产/；本包内数据以 supplementary/ 为根（b3_trans/、b3c_runs/、b5_results.csv、b6_caps/）；supplement 打包件内路径以 `supplementary/` 为根；ET5/6/7 重建件在包内 `experiments/et_rebuild_20260910/`＋`data/et_rebuild_20260910/`（GitHub 仓根同名路径，与论文 Data Availability 引用一致）。

## §1/§3 功率与周转（B5 多种子）

| 数字 | 证据 | 脚本 | 命令 |
|---|---|---|---|
| P(0.01)=0.039±0.001, P(0.10)=0.075±0.015, P(0.20)=0.089±0.018, plateau 0.088-0.103 | b5_multiseed/b5_results.csv | b5_multiseed/b5_extract.py, b5_stats.py | `python3 b5_extract.py b5_multiseed; python3 b5_stats.py` |
| 斜率 −2.707±0.123, CI [−2.80,−2.61], R² median 0.999 | 同上 | 同上 | 同上 |
| 变点 0.20（LOO 0.08-0.30 region） | 同上 | b5_stats.py（分段拟合） | 同上 |
| JT p<0.0002（1214/1390，全池 θᵢ<θⱼ 对宇宙） | 同上 | b5_stats.py | 同上 |
| 配对 5/5（P(0.10)>P(0.05)） | 同上 | b5_stats.py | 同上 |
| Turnover 表（birth/freeze/erase/reactivate ×13 θ） | 同上（birth_ev/erase_ev/freeze_ct/react_ct 列） | b5_extract.py | 同上 |
| T*(θ) 均值±sd（0.797±0.020 … 0.286±0.021；默认 0.690±0.010） | 同上 | b5_stats.py | 同上 |
| 剔点斜率 [−2.74,−2.68]（B4 LOO） | 同上 | LOO 分析（B4，记录于审稿处置单 §十一） | b5_results.csv 上 LOO 拟合 |
| cap 敏感性：slope −2.85~−2.44、P 方向 5/5 cap 保 | b6_caps/cap{050,080,099,100}/b5_results.csv | b6_caps/b6_analyze.py | `python3 b6_caps/b6_analyze.py` |

## §4 R(D)/bound/消除线

| 数字 | 证据 | 脚本 | 命令 |
|---|---|---|---|
| H(X)=7.850 bit（302 库）/8.571 bit（488 库） | snap_5000_theta005.tsv / snap_theta_0.05.tsv | hx_check.py | `python3 hx_check.py` |
| R(D) Δ：0.03/0.98 bit（top-k）、0.18→2.01→3.45 bit（θ′） | rd_bound.csv + rd_source（HUB 内） | rd_verify_ba.py | `python3 rd_verify_ba.py` |
| 0.200 聚类（58@0.200+9@0.199）与 frozen 上界 0.199983/0.199999 | snap_5000_theta005.tsv, snap_theta_0.05.tsv（col2+_frozen） | major1_prod_gap.py（含 census） | `python3 major1_prod_gap.py` |
| 生产 gap：Δ=0.68/0.77 bit（8.7%/9.0%）、top-k 差 +0.001 | snap_5000/snap_theta_0.05 + rd_source | major1_prod_gap.py | 同上 |
| 2D 面 D_t/D_s：0.135→0.368→0.763 | et_rebuild_20260910/（elim 扫描） | b_analyze_theta_sweep.py | 见该脚本头注 |

## §5 ET 系列

| 数字 | 证据 | 脚本 |
|---|---|---|
| ET5 CV 0.7188/0.2963（n=488） | et_rebuild_20260910/ | 该目录 rebuild 脚本 |
| ET6 426,698→107,768（−74.7%，6/6） | et_rebuild_20260910/ | 同上 |
| ET7 Wilcoxon p=1.00（3↑/3↓） | et_rebuild_20260910/ | 同上 |
| T* 律 T*=−2.69θ+0.838（seed42；多 seed CI 见 B5） | b5_results.csv | b5_stats.py |

## §6 ascendency（B3/B3C）

| 数字 | 证据 | 脚本 | 命令 |
|---|---|---|---|
| A/C 稳态 0.27-0.29、初值 0.363 | b3_ascendency/s42_t*_tr/trans.tsv | b3_ascendency/b3_analyze2.py | `python3 b3_analyze2.py` |
| (i) fidelity 轴 1/9 BREAKS | b3c_fidelity_axis/s{43,44,45}_t*/trans.tsv+act.tsv | b3c_fidelity_axis/b3c_analyze.py | `python3 b3c_analyze.py` |
| (ii) 9/9 HOLDS（终值 0.273-0.289<峰 0.377-0.385） | 同上 | 同上 | 同上 |
| control 门 520/443/399 逐位 | b3c_fidelity_axis/s43_t0.05/fluct.tsv vs b5_multiseed/s43_t0.05/fluct.tsv | b3c_gate.py | `python3 b3c_gate.py <fluct.tsv>` |

## 预注册件（判据先立后跑）

- B5：`B5_批任务书_20261226.md`；B6：`B6_批任务书_20261227.md`；B3：`B3_批任务书_20261227.md`；B3C：`B3C_批任务书_20261227.md`（判据句逐字抄自 §6.1）——均随本包发布（supplementary/ 内）

## 复现总入口

1. 补丁零影响证：CAP_M/FLUCT_TRANS env 未设=原行为（各批 control 门逐位 PASS 记录在任务书）
2. 全链重跑：`run_b5.sh`/`run_b6.sh`/`run_b3.sh`/`run_b3c.sh`（20000 步×fusion×显式 seed；b5 17.5h/8 并发，其余各 ~1h）
3. 提取→分析：extract → stats/analyze 脚本（上表命令）

## 增补（2026-12-28 修订批）

| 数字 | 证据文件 | 脚本 | 命令 |
|---|---|---|---|
| θ_eff 分布/占空比 29.5-35.8%/mean 2.13×θ/q75=4θ | teff_summary.tsv | run_b5ext.sh（THETA_EFF_TRACE） | 见 B5 任务书增补段 |
| (s,n) 带表 12 点（带内仅 n≤500；2.7-200×） | b7b12_checks/sn_band_table.txt | b7b12_checks/sn_band_table.py | `python3 sn_band_table.py <wiki2007_prefix96M.csv.zst>` |
| size 全 1 实证（3M 行） | b7b12_checks/sn_band_table.txt 首行 | 同上 | 同上 |
| 65-run Δ 分布（deciles −0.125~+0.0005；41/19/5） | b7b12_checks/b8_multiseed_delta.csv | b7b12_checks/b8b_b10a_fix.py | `python3 b8b_b10a_fix.py` |
| 13 点 P 均值+SD（逐种子直算） | b5_results.csv | b5_stats.py | `python3 b5_stats.py` |
| 逐种子窗口流（event frame 4 窗） | b5_multiseed run dirs（fluct.tsv，见 per-step 轨迹归档） | 内联统计（台账第十二节记推导） | — |
| T* vertex bootstrap CI −2.7~+0.19 | 同上 | 内联统计（10,000 seed resamples） | — |

## 2026-12-28 figure cosmetic sync

- fig_et_verdict: panel (b) turning-point annotation repositioned in-bounds (was clipped at the right edge)
- make_figs_et_v7.py 图5 block: panel (a) value labels given headroom (label was colliding with the panel title)
- All data, numbers and analyses unchanged.
