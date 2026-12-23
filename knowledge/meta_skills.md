# 算子调优元纪律（Meta-Skills — V7 纯实测版）

以下 7 条元规则全部由真实调优中的成败教训与线上评测踩坑沉淀而来，用于约束 AI Agent 与工程师的调优闭环。

## MS-01 开工红线门禁
动代码前必须先用精确 SoC 与 CANN 版本查询红线库：
```bash
python scripts/query_hub.py --redlines --soc <SoC> --cann <CANN> --json
```
- `version_bug` 红线严格按 CANN 版本精确匹配（例如 `RL-COMP-001` 仅命中 `9.1.0`，`RL-GRAPH-001/002` 仅命中 `8.2.RC1`）。
- 命中任何红线时立即改用 `safe_alternative`，禁止在已知 WA / OOM / 截断边界上反复试错。

## MS-02 二进制体积与本地门禁前置
任何新改动提交线上评测前，必须同时通过两道本地硬检：
1. **检查关键 kernel `.o` 体积**：必须压在 **32 KiB L1 I-Cache** 以内（实测 `v36` 压至 `22.2 KiB / 26.3 KiB` 提速立竿见影；Ascend 950 对应 Cube `32K` / Vector `16K` / SIMD-VF `8K`）。
2. **本地全量精度用例通过**：严禁绕过本地全量边界用例（如 `K=65536/65537`、`.5` 半整数舍入边界、非对齐 N-tail）直接提交。

## MS-03 连试 2 轮无增益立即架构跃迁
同一优化路径（如微调 `tileM` / `K_block` / 删屏障）连续 **2 轮**无有效增益，立即停止抠微参，切换更高维架构：
- 核间分工/并行度（如 Split-K、1C1V -> 1C2V、48-AIV Split-K FlashDecoding）。
- 访存与融合形态（如 `MIX_AIC_1_2` 单次 Launch、`gather2` + data/scale 同址、双缓冲 GM C scratch）。
- 实测依据：`14-contest-mhc-sinkhorn-a2` 删光 62 个 `PIPE_V` 屏障仅省 `0.14 µs/pass`；真正突破来自向量化（`3,048.97 -> 28.16 µs`）与跨步 DMA（`-18.0%`）。

## MS-04 每 3 个版本做一次减法消融
每迭代 **3 个版本**必须做一次主动减法：
- 合并冗余模板槽位（实测 `7-slot -> 4-slot / 2-slot` 显著降低二进制膨胀与分发开销）。
- 删除无收益的死分支、临时调试开关与未带来测得收益的同步/搬运改动。
- 每次减法后重新确认 `.o` 体积与全桶延迟未回退。

## MS-05 配对 A/B 与噪声底噪认知
- **OJ 噪声底噪**：`13-contest-mhc-expand-a2` 实测同一二进制在 OJ 上存在 **`5%-8%`（`±0.32` 分）** 波动，微弱涨幅必须复测。
- **循环外开销占比**：`c1`（`2.24 µs`）/ `c5`（`2.57 µs`）的实际 task-loop 工作量 `W` 仅 `0.55 µs`，**`87%-91%`（`4.16-4.36 µs`）在 task loop 之外**；`910B3` 上 `Task - aiv` 启动底噪约 `2.8-3.4 µs`。
- **平衡配对 A/B**：参考 `PR-15725` 对 `-2.36%` 微小收益的验证方式——平衡配对连赢 **`6/6`** 且对照组仅 **`-0.04%`** 才可采信。

## MS-06 Eager 与 Graph 双模式独立验收
绝不假设 “Eager 赢了 = Graph 也会赢”：
- `PR-13426`（`dispatch_ffn_combine` W8A8 MoE）在 Eager 模式端到端吞吐 **`+3.77% ~ +15.91%`**，但在 Graph 模式反而退化 **`-0.01% ~ -3.71%`**（并伴随 GSM8K NLL `+0.02856` / PPL `+2.90%`）。
- 凡涉及图编译/图捕获或融合算子上线，必须分别在目标运行模式与端到端精度指标（如 NLL/PPL）上验收。

## MS-07 实测正反例强制回写闭环
每完成一轮有效实验，无论成败都必须按 $\sigma=(c,s,e)$ 结构回写：
- **正例**写入 `data/empirical_skills.yaml`（`kind: verified`），仅允许 `L1`/`L2` 量化证据。
- **已证伪反例**写入 `data/empirical_skills.yaml`（`kind: anti_pattern`），**硬崩溃/WA/截断**写入 `data/verified_redlines.yaml`。
- 多步演进（含被回滚的分支）沉淀至 `data/tuning_traces.yaml`，严禁回写无实测数字的 `L3` 猜测。
