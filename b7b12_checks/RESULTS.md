=== B8: baseline discrimination (B8 判据: 随机Δ-生产Δ>0.5bit=判别力确立; <0.05bit=降格) ===
snap_theta_0.01.tsv: n=426 k=130 H=7.401(MM 8.121) d_prod=0.620 d_topk=0.611 d_freq=0.620 d_diff=+0.0092 d_rand=1.470 [1.296,1.565]
snap_theta_0.02.tsv: n=418 k=100 H=7.763(MM 8.483) d_prod=0.641 d_topk=0.629 d_freq=0.641 d_diff=+0.0119 d_rand=1.266 [1.137,1.414]
snap_theta_0.03.tsv: n=431 k=113 H=8.073(MM 8.793) d_prod=0.698 d_topk=0.696 d_freq=0.698 d_diff=+0.0020 d_rand=1.357 [1.291,1.398]
snap_theta_0.05.tsv: n=488 k=125 H=8.571(MM 9.291) d_prod=0.772 d_topk=0.772 d_freq=0.772 d_diff=+0.0003 d_rand=1.155 [1.117,1.193]
snap_theta_0.08.tsv: n=611 k=119 H=9.078(MM 9.798) d_prod=0.757 d_topk=0.757 d_freq=0.757 d_diff=-0.0002 d_rand=0.911 [0.897,0.925]
snap_theta_0.10.tsv: n=923 k=100 H=9.735(MM 10.455) d_prod=0.604 d_topk=0.605 d_freq=0.604 d_diff=-0.0007 d_rand=0.630 [0.626,0.633]
snap_theta_0.15.tsv: n=594 k=96 H=9.175(MM 9.895) d_prod=0.669 d_topk=0.671 d_freq=0.669 d_diff=-0.0021 d_rand=0.693 [0.691,0.695]
snap_theta_0.20.tsv: n=996 k=145 H=9.924(MM 10.645) d_prod=0.589 d_topk=0.602 d_freq=0.589 d_diff=-0.0131 d_rand=0.586 [0.583,0.590]

=== B8b: multi-seed d_diff on 55 run snaps (B8 判据: 95% CI) ===
n_runs=55 d_diff mean=-0.0283 sd=0.0528 median=-0.0004 bootstrap95%[-0.0429,-0.0150] min=-0.1560 max=+0.0575
within-0.01bit runs: 34/55

=== B10a: 4 activity statistics -> T* law slopes per statistic (act.tsv, 5-seed, 8pt branch) ===
stat      seed-slopes                                     mean    sd     R2med
Tmean     [np.float64(-2.604), np.float64(-2.535), np.float64(-2.756), np.float64(-2.728), np.float64(-2.45)]  -2.615 0.129 0.9971
Tmedian   [np.float64(-3.671), np.float64(-3.637), np.float64(-3.869), np.float64(-3.841), np.float64(-3.765)]  -3.757 0.102 0.9987
Tlogmean  [np.float64(-3.161), np.float64(-3.1), np.float64(-3.373), np.float64(-3.3), np.float64(-3.132)]  -3.213 0.117 0.9884
Tlowmass  [np.float64(-4.07), np.float64(-3.843), np.float64(-4.183), np.float64(-4.019), np.float64(-3.885)]  -4.000 0.139 0.7848

B10a 判据 (|slope| 同量级<0.5 差且 R2>=0.95): 
  Tmean: mean slope -2.615 vs Tmean -2.615 -> PASS
  Tmedian: mean slope -3.757 vs Tmean -2.615 -> CHECK
  Tlogmean: mean slope -3.213 vs Tmean -2.615 -> CHECK
  Tlowmass: mean slope -4.000 vs Tmean -2.615 -> CHECK

## M8: independent-criterion miss-ratio protocol (referee round 2)

First-half training / second-half evaluation (1.5M requests each); all sizes 1.

| k (frac) | static LFU hit | LRU hit | Belady MIN hit | LFU-MIN (pp) | LRU-MIN (pp) |
|---|---|---|---|---|---|
| 1,907 (1%) | 0.7366 | 0.6742 | 0.7923 | -5.57 | -11.81 |
| 9,538 (5%) | 0.8513 | 0.8089 | 0.8839 | -3.27 | -7.50 |
| 19,077 (10%) | 0.8890 | 0.8582 | 0.9081 | -1.91 | -4.98 |
| 38,154 (20%) | 0.9167 | 0.8932 | 0.9182 | -0.15 | -2.50 |

Frequency-ranked selection runs 0.15-5.6 pp below the offline-optimal ceiling (Belady MIN), while recency (LRU) trails by 2.5-11.8 pp; the frequency set beats LRU by 3-6 pp (the two mechanisms are distinct on this trace).
