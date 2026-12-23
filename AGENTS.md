# Ascend Operator Empirical Hub — Agent 操作协议（V8 公开纯实测版）

> **诚实边界声明**：本仓库当前收录的 **全部条目均为 `provenance: public_verified`（公开可复核的真机实测 PR / 赛题优化日志 / 技术深潜报告，且每条均提供文件级 `https://` 溯源链接）**。仓库已移除所有无公开日志支撑的样例条目、通用编程常识、纯手册摘要、含 `TBD` 的规格表与独立方法论目录 `knowledge/`。未来新增团队自有上机实测日志时，按 `provenance: first_party` 录入并附带脱敏 before/after 数值。

## 1. 标准 4 步检索流程（写代码前必执行）

```bash
# Step 0: 查询当前 SoC + CANN 版本的已证实红线（version_bug 仅精确匹配对应 CANN 版本）
python scripts/query_hub.py --redlines --soc <SoC> --cann <CANN> --json

# Step 1: 查询真机微基准实测硬件边界（无 TBD 纸面规格）
python scripts/query_hub.py --limits --soc <SoC> --json

# Step 2: 查询 L1 量化正反例三元组 σ=(c,s,e) 与多步消融轨迹
python scripts/query_hub.py --skills --soc <SoC> --op-class <op> --json
python scripts/query_hub.py --traces --soc <SoC> --json

# Step 3: 读取下方 5 条绑定实测证据的操作规则（OR-01 ~ OR-05）
python scripts/query_hub.py --rules --json
```

## 2. 绑定实测证据的 Agent 操作规则（Operational Rules）

## OR-01 开工先过精确版本红线门禁
改任何内核或构图代码前先查 `--redlines --soc <SoC> --cann <CANN>`：
- `K > 65535` 必须分流避免 `Matmul` API tiling 截断（`RL-API-001`）。
- 量化半整数 `.5` 边界禁止盲信向量 FP32 除法 + `CAST_RINT`（`RL-PREC-001`）。
- CANN `8.2.RC1` 下禁止 `torchair` fwd+bwd 编 rotary（`RL-GRAPH-001`）及依赖 `torch._foreach_copy_` 自动更新 `Tensor._version`（`RL-GRAPH-002`）。
- CANN `9.2.0.B020` 注意 `mat_mul_v3` 无符号 `head - tail` 下溢（`RL-TILING-001`）。
- 64K Prefill 禁止物化稠密布尔 mask 避免 `>40 GiB` 与 `AICORE_TIMEOUT (507014)`（`RL-MEM-002`）；BatchMatmul Scalar 兜底硬锁 `B*M*N*K <= 8192`（`RL-SCALAR-001`，实测误入慢 `395x` 且 WA）。

## OR-02 敬畏噪声底噪并要求平衡配对 A/B
- 在微秒级小 Shape 场景，不得把单次波动当成收益：`910B3` 同二进制 OJ 噪声实测达 **`5%-8%`（`±0.32` 分）**（`HW-910B3-NOISE-001`、`KS-MYTH-003`），`c1 (2.24 µs)` / `c5 (2.57 µs)` 有 **`87%-91%`（`4.16-4.36 µs`）** 耗时在 task loop 之外，`Task-AIV` 启动底噪约 **`2.8-3.4 µs`**（`HW-910B3-LAUNCH-001`）。
- 微小收益（如 `1%-3%`）必须像 `KS-SYNC-002` 一样采用平衡配对 A/B 验证（**`6/6` 配对全胜、对照组仅 `-0.04%`** 才采信）。

## OR-03 连续 2 轮无增益立即切换架构维度
- 禁止在低收益微调上打转：`KS-MYTH-002` / `HW-910B3-BARRIER-001` 实测删光每 pass 全部 62 个 `PipeBarrier<PIPE_V>` 仅省 **`0.14 µs/pass`（`2.26 ns/barrier`）**，Scalar 收益为 `0`。
- 真正的数量级突破均来自架构级跃迁：跨步突发 DMA（`KS-DMA-004` `1024x6` **`-18.0%`**）、短 M 长 K Split-K `K_block=1024`（`KS-SPLITK-001` **`2.10x`**）、`MIX_AIC_1_2` 异构融合（`KS-MIX-001` Eager **`2.67x-3.69x`**）、48-AIV Split-K FlashDecoding（`KS-QSA-001` `B=32` **`5.36x`**）与 Ascend 950 `1C2V + gather2`（`KS-A5-MTE2-001` **`410/360 TFLOPS`**）。

## OR-04 严格区分 Eager 与 Graph 双模式验收
- 严禁把 Eager 提速直接外推为 Graph 提速：`KS-MYTH-004`（`PR-13426`）实测 W8A8 MoE 在 Eager 吞吐 **`+3.77% ~ +15.91%`**，但在 Graph 模式反而退化 **`-0.01% ~ -3.71%`**（且伴随 GSM8K NLL `+0.02856` / PPL `+2.90%`）。
- 涉及图编译/图捕获或融合核改动，必须同时在目标运行模式与端到端精度指标上验收；必要时确认 HF 4D mask 未静默关闭 NPU FlashAttention（`KS-MYTH-006`：导致 `25x` 注意力退化与 `8.7%` MFU）。

## OR-05 分 Shape 桶消融与强制量化回写
- 禁止用单一激进 Tiling/Split 覆盖全区间：`KS-MYTH-005` 实测 N-Split 在 `M=512,N=2048,K=128` 退化 **`83.2 -> 190.3 µs`（`+129%`）**；`KS-MYTH-001` 实测 Matmul 直写 UB 在 `64x4096x128` 退化 **`82.8 -> 112.9 µs`（`+36%`）**。
- 回写任何新正反例前必须附带可校验量化数字（耗时、周期、带宽、TFLOPS、加速比或错误码）与明确 `provenance`（`public_verified` 必须给文件级 URL，`first_party` 留存脱敏实测上下文），并通过：
  ```bash
  python scripts/build_readme.py --check
  python scripts/build_readme.py --self-test
  python scripts/check_freshness.py --offline --json
  ```

## 3. 允许目录与文件清单

| 路径 | 职责 |
| --- | --- |
| `data/verified_redlines.yaml` | 8 条昇腾特有、公开可复核实测红线 |
| `data/empirical_skills.yaml` | 22 条全 `L1` 量化正反例三元组 $\sigma=(c,s,e)$ |
| `data/tuning_traces.yaml` | 5 条公开真机多步消融轨迹 |
| `data/measured_hw_limits.yaml` | 6 条零 `TBD` 真机微基准/实测硬件边界 |
| `scripts/{build_readme,query_hub,check_freshness}.py` | 零依赖硬门禁、负样本自测、CLI 检索与在线死链检查 |
| `.github/workflows/{build-docs,check-links}.yml` | 已启用的真实 GitHub Actions 云端质检 |
