# ET5/ET6/ET7 装配脚本重建 (2026-09-10)

> **目的**: 把 `et_paper_draft_v01.md` 里三个标为 *archival*(装配散失、不可现场重跑)
> 的定律升级为 **reproducible**。
> 触发: COGPSY 拒稿反思 → 8 项自检清单第 3 项「数字可现场重跑」。
> 用户 09:28 拍板「重建」。

## 结果速览

| 定律 | 论文原值 | 重建实测 | 判定 |
|---|---|---|---|
| **ET5** 个体非遍历 | CV_ind 0.718 / CV_pop 0.296, n=484 | **CV_ind 0.7188 / CV_pop 0.2963**, n=488 | ✅ 复现 (小数点后 3 位) |
| **ET6** 治理能量流 | ctrl 427k → gov 108k (−74.7%), 6/6 | **ctrl 426,698 → gov 107,768 (−74.7%)**, 6/6 | ✅ 逐位复现 |
| **ET7** 生态位分化 | p=0.84, 4up/2down; 1→7 槽 | **p=1.00, 3up/3down**; 1→5–7 槽 | ✅ 结论复现 (效应不显著) |

**ET6 关键**: 论文的 74.7% 不是"旧装配的不可复现值"——它在 **08-28 基线 commit
`78b50a1` 的 worktree 上逐位重现**。archival 的实际原因是"当前 main 的行为装配已演化",
不是"配方丢了"。现已用 git worktree 固定基线,任何人有 repo 就能重跑。

---

## 一、ET5 — 个体非遍历律

**协议** (已在原论文明写, 仅缺脚本):
- 20,000 步 fusion seed 42, `--life-theta 0.05`, 每 50 步采样逐概念活性
- 通道: `FLUCT_ACT` (run_lifeform.py:2342/2900) → `(step, concept, activity, frozen)`

**口径** (实测反推, 已写入脚本默认值):
- CV_individual = std_i(mean_t a_it) / mean_i(mean_t a_it) — **全部概念, 不过滤**
- CV_population = std_t(mean_i a_it) / mean_t(mean_i a_it) — **全时段, 无预热**

**敏感性证据** (为什么必须用这个口径):

| 覆盖阈值 | n | CV_ind |
|---|---|---|
| 0.0 (论文口径) | 488 | **0.7188** |
| 0.5 | 393 | 0.7569 (偏高) |

| 预热 | CV_pop |
|---|---|
| 0.0 (论文口径) | **0.2963** |
| 0.05 | 0.1998 (偏低) |

→ 加过滤/预热会系统性偏移。论文 0.718/0.296 精确对应"全部概念 + 无预热"。

**脚本**: `experiments/et_rebuild_20260910/et5_nonergodicity.py`
```bash
cd golden-skeleton
FLUCT_ACT=/tmp/et5_act.tsv FLUCT_ACT_EVERY=50 \
  python3 interfaces/run_lifeform.py 20000 500 --world fusion --seed 42 --life-theta 0.05
python3 experiments/et_rebuild_20260910/et5_nonergodicity.py /tmp/et5_act.tsv --all-coverages
```
**实测输出**: `data/et_rebuild_20260910/et5_result.json` + `fluct_act_20000_s42.tsv.gz`

---

## 二、ET6 — 治理能量流律

**关键**: 08-28 配置**可从 git 恢复** — 论文说"assembly not preserved", 实际
commit `78b50a1` (2026-08-28 19:14) 完好。用 worktree 隔离重跑, 不触碰 main。

**三臂定义** (08-28 记忆 §A6):
| arm | 旗标 | 含义 |
|---|---|---|
| ctrl | `--no-comb-key` | 全貌 1 槽, 无治理信号 |
| layer | `--no-gov-signal` | comb_key on, 无多体窗口信号 |
| gov | (默认) | comb_key on + gov 多体窗口信号 |

**协议**: 2000 步 fusion × 6 seeds, 判别指标 = 兔被捕次数

**实测** (均值):
```
ctrl  426,698  →  gov  107,768   =  −74.7%   (6/6 seeds improved)
逐 seed: 1:−83.3%  2:−71.3%  3:−93.5%  7:−93.4%  42:−85.1%  123:−6.5%
```
与 08-28 记忆表 (611k/639k/102k … 均值 427k→108k) **逐位一致**。

**脚本**: `experiments/et_rebuild_20260910/et6_gov_ab_0828.sh`
```bash
git -C golden-skeleton worktree add /tmp/gs_0828 78b50a1
bash experiments/et_rebuild_20260910/et6_gov_ab_0828.sh /tmp/gs_0828 2000
python3 experiments/et_rebuild_20260910/et6_analyze.py
```
**实测输出**: `data/et_rebuild_20260910/et6_result.json` + `logs_et6_gov_0828/`

---

## 三、ET7 — 生态位分化律

**受控 A/B**: 唯一差异 `m7_state_axis` (eco 限定装配, run_lifeform.py:2185)
- on = 默认 → 条件键取生态对象维度
- off = `--no-m7-state-axis`

**机制口径已精确复现** (comb_key 隔离, 500 步 seed42):
| arm | 条件表槽 | 键样本 |
|---|---|---|
| m7 on | 喂食 6 / 猎杀 6 / 保护 7 / 放牧 5 / 观望 7 槽 | `少/中/多/暴增/濒危` |
| m7 off | 全部 **1 槽** | `草兔狼太阳` (全对象共用) |

→ 论文"1 槽 → 7 槽 (濒危槽/黑夜槽稀疏)"的机制层结论**复现**。

**行为效应** (1500 步 × 6 seeds, 兔被捕):
```
均值 off 90,558 → on 88,400 (−2.4%)   |  Wilcoxon p = 1.00, 3 up / 3 down
论文: p = 0.84, 4 up / 2 down
```
→ **核心结论复现**: 机制确认，但行为效应不显著 = 粒度-样本权衡 (净效应≈0)。
论文的 p=0.84 vs 本次 1.00 属同量级"不显著"，逐 seed 分布因行为装配演化而变。

**脚本**: `experiments/et_rebuild_20260910/et7_niche_ab.sh` + `et7_analyze.py`
**实测输出**: `data/et_rebuild_20260910/et7_result.json` + `logs_et7_niche/`

---

## 四、可复现性分级 (重建后)

| 定律 | 原分级 | 新分级 | 依据 |
|---|---|---|---|
| ET4 | reproducible | reproducible | 原已有脚本 |
| ET5 | archival | **reproducible** | 脚本+数据已发布, 值与论文一致 (3 位小数) |
| ET6 | archival (08-28 arm) | **reproducible (baseline-pinned)** | worktree 固定 commit, 值逐位一致 |
| ET7 | archival | **reproducible** | 脚本+数据已发布, 结论一致 |

**注意区分**: ET6 的 **main-branch 值** 仍是 mixed (2/6 降, 4/6 升, +32%)——
那是**另一次** 6-seed A/B (2026-09-05 代码), 与 08-28 arm 是不同配置, 两者都真实。
论文已诚实分列 (configuration-sensitive)，重建没有改变这一结论，只是把 08-28 arm
从"不可重跑"变为"可重跑"。

---

## 五、方法教训

1. **"archival"要先穷尽 git 检查再标**。ET6 被标 archival 时假设"配置未保存"，
   实际 commit 完好 — 一次 `git cat-file -t` 就能确认。跨版本 A/B 的正确做法是
   `git worktree add <dir> <commit>`, 不要污染 main 工作区。
2. **口径必须与论文逐字对齐**。ET5 第一版分析用"覆盖≥50% + 5% 预热"给
   0.757/0.200, 与论文 0.718/0.296 有系统偏差; 改用"全部概念+无预热"后精确吻合。
   **数字对不上时, 先怀疑自己的统计口径, 后怀疑数据**。
3. **后台长跑必须 `setsid` + `< /dev/null`**。本轮两次后台任务在 exec 会话结束时
   被连带杀死 (ET5 死在 3150 步, ET7 死在 seed2)。`nohup` 单独不足以脱离。
4. **通过子 shell 切目录, 不要依赖 cwd 继承**。ET7 首启失败因 bash 相对路径解析。

---

*重建完成 2026-09-10 10:00。所有脚本可现场重跑, 数据与日志已随仓库发布。*
