# Ascend Operator Empirical Hub — Agent 操作协议（V11 · 910B 系列 Ascend C++ 纯实测版）

> **诚实边界声明**：V11 严格聚焦 **910B / Atlas-A2（`DAV_2201`）Ascend C++ 底层微架构**，共收录 **49 条**纯实测记录：其中 **`first_party` = 33 条**（本机云端 Ascend 910B4 `20 AIC / 40 AIV` + `CANN 9.2.1` 全量 `MB-01..MB-18` 微基准，归档 26 份零异常原始 CSV/探针 + 30 份可复现 `benchmarks/suite/` 源码与一键脚本），**`public_verified` = 16 条**（`HyosungSink/CANN-AscendC-optimization-Cases` 与 `vllm-project/vllm-ascend`）。

## 1. 标准 4 步检索流程（写 Ascend C++ 内核前必执行）

```bash
# Step 0: 查询当前 910B 子型号 + CANN 版本的已证实红线
python scripts/query_hub.py --redlines --soc 910B4 --cann 9.2.1 --json

# Step 1: 查询真机微基准实测硬件边界（启动矩阵、L2/HBM 带宽、同步延迟、栈溢出、False Sharing）
python scripts/query_hub.py --limits --soc 910B4 --json

# Step 2: 查询 L1 量化正反例三元组 σ=(c,s,e) 与实测轨迹
python scripts/query_hub.py --skills --provenance first_party --json
python scripts/query_hub.py --skills --op-class ub --json
python scripts/query_hub.py --traces --soc 910B --json

# Step 3: 读取下方 5 条绑定实测证据的操作规则（OR-01 ~ OR-05）
python scripts/query_hub.py --rules --json
```

## 2. 绑定实测证据的 Agent 操作规则（Operational Rules）

## OR-01 开工先过 910B 精确版本红线与 API 陷阱门禁
- **`WholeReduceSum` `uint8_t` 回绕陷阱（`RL-B4-REDUCE-001`）**：单次 `repeatTimes >= 256`（如 `L=16384, mask=64 -> reps=256`）在 910B4 上静默返回 `4096.00`（`4x` 错误）；必须分块保证 `reps <= 255` 或改用 `halving_fold_fp32` / `ReduceSum<float>`。
- **`DAV_2201` 无 `L1 -> GM DataCopy`（`RL-B4-AIC-001`）**：通用读写搬运保留在 AIV（192 KiB UB），AIC 仅用于只读或 Matmul/FixPipe。
- **跨代际/版本隔离（`RL-COMM-001` / `RL-TILING-001` / `KS-B4-CANN921-001`）**：`CANN 9.2.1` 实测 `noinline` 与 `+16B` 非对齐 `DataCopy` 均 `PASS`，不得盲目外推 `9.1.0` 的 `version_bug`；`bisheng` 直启 `MIX_AIV_1_0` 报 `ret 107044`（`RL-B4-MIXAIV-001`）。

## OR-02 尊重冷启动 I-Cache 阶跃与循环外底噪
- 910B4 `empty_aiv bd=40` 冷启 `first=9.02 µs` vs 热态 `hot=2.32 µs`（`HW-910B4-LAUNCH-MATRIX-001`），按 `40/gcd(40,b)` 阶跃预热；`910B3` 同二进制 OJ 噪声达 `5%-8%`（`HW-910B3-NOISE-001`）。
- Host 预计算 TensorList 偏移消去 `header[0]/8` 间接 GM 读（`KS-B4-HDR-001`：40 核 `-30.6% ~ -33.0%`）；保持热路径独立小核，禁止盲目合并进单一 `switch`（`KS-B4-SWITCH-001`：`+12.7%` 退化）。

## OR-03 严格避开 2D DataCopyPad 与 256B False Sharing 悬崖
- 严禁 2D `DataCopyPad` 以 `blockLen < 32B` 做 MTE3 写出（`KS-B4-DCP-001`：`4B` 暴跌 **`375.83x`**）或 `bl <= 128B` 做 MTE2 读入（`32B` 暴跌 **`25.58x`**，`isPad=1` **`33.80x`**）。
- 40 核并发写 GM 每核 `pitch` 必须 >= **`256 B`**（`KS-B4-FSHARE-001`：`4B` `413.84 µs` vs `256B` `40.84 µs`，差 **`10.13x`**）。
- 大载荷 `64 MB` 优先 UB `depth=2`（`80-96 KiB/槽`，`KS-B4-PIPE-001`：`963-964 GB/s`）；40 核 Tiling 标量热字段直接标量读避免 >=8 KB DMA 争抢（`KS-B4-TILING-001`：`3.77x`）。

## OR-04 选对片上重排、UB 步长与标量栈上限
- 片上重排优先 `GatherMask<u16>` / `Copy+Or`（`37-42 GB/s`）与 `Gather<u32>`（精确 `2.00x` 快于 `u16`）；字节级优先 `Or` 掩码拼缝（`KS-B4-U8-001`：`2.01x`）。严禁 `__ubuf__` 裸指针标量搬运（`KS-B4-RAWPTR-001`：恒定 `0.26 GB/s`，慢 `59.5x`）。
- `TransDataTo5HD<half>` 行步长避开 `32B` 偶数倍（`KS-B4-BANK-001`：`+48%` Bank 冲突）。
- 局部栈数组硬控 **`< 256 B`**（`KS-B4-SPILL-001`：`512 B` 溢出跳升 `5.17x`）；多输入 `n<=64` 循环外 `hoist_local`，警惕 `n=128` 悬崖（`KS-B4-MPTR-001`：`15.3x`）。

## OR-05 同步/归约按实测交叉点决策，并强制通过 V11 门禁
- `PipeBarrier<PIPE_V>` 仅 `2.26-3.87 ns`（`KS-MYTH-002` / `HW-910B4-SYNC-LATENCY-001`），严禁无收益删屏障。
- `k<=40` 核 `4 KB` FP32 优先单核 `SetAtomicAdd`（`KS-B4-ATOM-001`：`3.34` vs `6.90 µs`，快 `2.07x`）；多路并行优先按行分核（`KS-B4-SPLIT-001`：最高快 `12.41x`）。
- 回写任何新记录必须运行：
  ```bash
  python scripts/build_readme.py --check
  python scripts/build_readme.py --self-test
  python scripts/check_freshness.py --offline --json
  ```

## 3. 允许目录与文件清单

| 路径 | 职责 |
| --- | --- |
| `data/verified_redlines.yaml` | 6 条 910B Ascend C++ 已证实红线（3 一手 + 3 公开） |
| `data/empirical_skills.yaml` | 30 条全 `L1` 910B 量化正反例三元组（21 一手 + 9 公开） |
| `data/tuning_traces.yaml` | 2 条真机实测轨迹（1 一手 910B4 + 1 公开 910B3） |
| `data/measured_hw_limits.yaml` | 11 条零 `TBD` 实测硬件边界（8 一手 910B4 + 3 公开 910B3） |
| `benchmarks/910b4_microbench/` | 20 份云端 910B4（CANN 9.2.1）原始 CSV 与 `ENV_PROBE.txt` |
| `scripts/{build_readme,query_hub,check_freshness}.py` | 零依赖 7/7 负样本硬门禁（含 CSV 完整性校验）、CLI 检索与死链检查 |
| `.github/workflows/{build-docs,check-links}.yml` | GitHub Actions 自动质检 |
