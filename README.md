# Ascend Operator Empirical Hub（V10 · 910B 系列 Ascend C++ 底层微架构纯实测版）

[![Validate V10 910B Pure-Empirical Data & README Sync](https://github.com/namelessmemory/ascend-operator-hub/actions/workflows/build-docs.yml/badge.svg)](https://github.com/namelessmemory/ascend-operator-hub/actions/workflows/build-docs.yml)

> **诚实环境与口径声明**：V10 严格收敛至 **910B / Atlas-A2（`DAV_2201`）Ascend C++ 底层微架构**（彻底剔除 V9 中的 `910C/Atlas-A3`、`Ascend-950/Atlas-A5`、`310P`、`Triton` 与 `TileLang` 条目）。共 **46** 条实测记录：其中本机云端 **Ascend 910B4（`20 AIC / 40 AIV`, `NpuArch=2201`, `32 GiB HBM`, `96 MiB L2`, `192 KiB UB`, `512 KiB L1`, `1.5 GHz`）+ `CANN 9.2.1`** 一手实测 `first_party` = **30** 条（附 **20** 份原始 CSV/探针文件），公开可复核 `public_verified` = **16** 条（来自 `HyosungSink/CANN-AscendC-optimization-Cases`, `vllm-project/vllm-ascend`）。**绝不把 `910B4 / CANN 9.2.1` 冒充为 `910B3 / CANN 9.1.0`。**

## 目录
- [数据总览](#数据总览)
- [910B4（CANN 9.2.1）MB-01~MB-18 关键实测速查](#910b4cann-921mb-01mb-18-关键实测速查)
- [Agent 快速检索](#agent-快速检索)
- [已证实 910B 红线](#已证实-910b-红线)
- [实测正例经验（L1）](#实测正例经验l1)
- [已证伪反例与踩坑（L1）](#已证伪反例与踩坑l1)
- [真机实测轨迹](#真机实测轨迹)
- [真机实测硬件边界](#真机实测硬件边界)
- [归档原始微基准 CSV](#归档原始微基准-csv)

## 数据总览

| 数据集 | 文件 | 条数 | `first_party` / `public_verified` | 门禁强度 |
| --- | --- | ---: | :---: | --- |
| 已证实 910B 红线 | [data/verified_redlines.yaml](data/verified_redlines.yaml) | 6 | 3 / 3 | `version_bug` 精确锁版本 + 证据路径校验 |
| 实测正例经验（`verified`） | [data/empirical_skills.yaml](data/empirical_skills.yaml) | 17 | 11 / 6 | 全 `L1` + 量化正则 + 910B 纯净度门禁 |
| 已证伪反例（`anti_pattern`） | [data/empirical_skills.yaml](data/empirical_skills.yaml) | 10 | 7 / 3 | 全 `L1` + 量化正则 + 910B 纯净度门禁 |
| 真机实测轨迹 | [data/tuning_traces.yaml](data/tuning_traces.yaml) | 2 | 1 / 1 | `final_result` 量化正则 + 原始数据溯源 |
| 真机实测硬件边界 | [data/measured_hw_limits.yaml](data/measured_hw_limits.yaml) | 11 | 8 / 3 | 零 `TBD`/`TODO` + 量化单位强校验 |
| 原始微基准归档 | [benchmarks/910b4_microbench/](benchmarks/910b4_microbench/) | 20 文件 | 100% 一手 910B4 原始 CSV | 磁盘存在且非空强校验 |
| 证据锚定操作规则 | [AGENTS.md](AGENTS.md) | 5 | 绑定库内实测 ID | 无独立 `knowledge/` 目录 |

## 910B4（CANN 9.2.1）MB-01~MB-18 关键实测速查

| 编号 | 测试主题 | 实测关键数值（ verbatim CSV ） | 原始文件 |
| --- | --- | --- | --- |
| `MB-01` | 空核/32B 启动矩阵与 I-Cache 阶跃 | `empty_aiv bd=40`: `first=9.02 µs` / `hot=2.32 µs`（关闭 PMU `9.42 / 2.14 µs`）；`copy32_mix_aic bd=4`: `0.52 µs` | [MB-01](benchmarks/910b4_microbench/MB-01/results.csv) |
| `MB-02` | 模板 Key 数与合并 switch | `nkeys 1->48`: 编译 `7.004->11.187 s`, `.text 109,812->116,980 B`；合并 switch `hot 2.52/2.60->2.91/2.86 µs`（`+12.7%`） | [MB-02](benchmarks/910b4_microbench/MB-02/results.csv) |
| `MB-03` | TilingData 40 核广播争抢 | `dcp_full bd=40 aiv_mte2`: `<=4KB: 0.106-0.133 µs` -> `12KB: 0.4875 µs`（`3.77x`）；`scalar_16B` 恒 `2.50 µs` | [MB-03](benchmarks/910b4_microbench/MB-03/results.csv) |
| `MB-04` | `header[0]/8` vs Host 预计算 | `bd=40 64KB`: `3.82->2.55 µs`（`-33.0%`）；`1MB`: `4.12->2.86 µs`（`-30.6%`） | [MB-04](benchmarks/910b4_microbench/MB-04/results.csv) |
| `MB-05` | 1D 搬运 Roofline | `16MB bd=40`: `11.391 µs`（`2,945.7 GB/s` L2）；`64MB bd=20`: `171.664 µs`（`781.86 GB/s`） | [MB-05](benchmarks/910b4_microbench/MB-05/results.csv) |
| `MB-06` | 2D `DataCopyPad` 非对齐悬崖 | `4MB st=0`：MTE3 `bl=4B` **`1,195.134 µs`（`375.83x`）** -> `32B` `3.36 µs`；MTE2 `32B` `81.351 µs`（`25.58x`）-> `512B` `3.22 µs` | [MB-06](benchmarks/910b4_microbench/MB-06/results.csv) |
| `MB-07` | UB 流水深度与分槽事件 | `64MB bd=40`：`d=2 (80K/96K)` **`139.263-139.363 µs`（`963-964 GB/s`）** vs `d=6` `141.793 µs`（`+1.8%`） | [MB-07](benchmarks/910b4_microbench/MB-07/results.csv) |
| `MB-08` | AIV vs AIC vs MIX | `DAV_2201` 无 `L1->GM DataCopy`；AIC 只读 `64MB`: `19.021 µs` vs AIV 读写 `145.282 µs` | [MB-08](benchmarks/910b4_microbench/MB-08/results.csv) |
| `MB-09` | 8 Shape 片上重排天梯 + `u8` | `f16_r3001_416B`: `gathermask_u16 41.50 GB/s` / `copy_or 37.39 GB/s` >> `raw_ptr==getset 0.26 GB/s`；`u8` `Or` 快 `2.01x` | [MB-09](benchmarks/910b4_microbench/MB-09/results.csv) |
| `MB-10` | UB Bank 冲突奇偶步长 | `TransDataTo5HD` 偶数倍 `aiv_vec=1.805-1.808 µs` vs 奇数倍 `1.224 µs`（**`+48%`**）；`Gather<u32>` 精确 `2.00x` 快于 `u16` | [MB-10](benchmarks/910b4_microbench/MB-10/results.csv) |
| `MB-11` | 多输入指针读取（`n=2..128`） | `loops=16 n=64`: `hoist 12.67 µs` < `gm 19.83` < `ub 23.25`；`n=128` 陡增至 `194.18-213.73 µs`（`15.3x`） | [MB-11](benchmarks/910b4_microbench/MB-11/results.csv) |
| `MB-12` | 行切分 vs 输入组切分 | `row` 5 组全胜，`rows=3072 bd=40`：`3.13 µs` vs `col_group 38.83 µs`（**`12.41x`**） | [MB-12](benchmarks/910b4_microbench/MB-12/results.csv) |
| `MB-13` | 同步原语精确延迟表 | `PIPE_MTE2=2.112 ns`, `S_MTE3=2.239 ns`, `MTE2_V=2.708 ns`, `PIPE_V=3.873 ns`, `PIPE_ALL=4.107 ns`, `V_S=4.545 ns` | [MB-13](benchmarks/910b4_microbench/MB-13/results.csv) |
| `MB-14` | 栈局部数组溢出阈值 | `aiv_scalar`: `0B=1.532`, `256B=3.681` -> **`512B=19.006 µs`（`5.17x` 跳变）** | [MB-14](benchmarks/910b4_microbench/MB-14/results.csv) |
| `MB-15` | CANN 9.2.1 红线探针 | 6 宽度单字节核 `PASS`；`+16B DataCopy` `rc=0`；`noinline` 冷热 `PASS`（`2.79` vs `2.71 µs`） | [MB-15](benchmarks/910b4_microbench/MB-15/results.csv) |
| `MB-16` | `SetAtomicAdd` vs Workspace | `k=40 4KB FP32`: 单核 `atomic_all 3.34 µs`（`exact=640.0`）vs 两阶段 `2.73+4.17=6.90 µs`（**快 `2.07x`**） | [MB-16](benchmarks/910b4_microbench/MB-16/results.csv) |
| `MB-17` | Vector 归约与 `uint8_t` 坑 | `L=4096 halving 1.78` vs `reduce_fp32 2.87 µs`；**`WholeReduceSum reps=256` 静默返回 `4096.00`** | [MB-17](benchmarks/910b4_microbench/MB-17/results.csv) |
| `MB-18` | 40 核 False Sharing 边界 | `p=4B 413.84 µs (10.13x)` -> `32B 168.6 µs (4.13x)` -> `128B 51.7 µs (1.27x)` -> **`256B 40.8 µs (1.00x)`** | [MB-18](benchmarks/910b4_microbench/MB-18/results.csv) |

> **注（数据诚实说明）**：`MB-09` 的 `gather_u16_adds` 在 `row_bytes % 32 != 0`（`row_u16 % 8 != 0`）的 4 个 Shape 上未产出 `op_summary` 记录，故 `MB-09/results.csv` 共 60 条有效实测行（其余 7 种原语覆盖全部 8 Shape）。

## Agent 快速检索

详见 [AGENTS.md](AGENTS.md) 与 [CONTRIBUTING.md](CONTRIBUTING.md)。零依赖 CLI：

```bash
python scripts/query_hub.py --redlines --soc 910B4 --cann 9.2.1 --json
python scripts/query_hub.py --limits --soc 910B4 --json
python scripts/query_hub.py --skills --provenance first_party --json
python scripts/query_hub.py --skills --kind anti_pattern --json
python scripts/query_hub.py --skills --op-class ub --json
python scripts/query_hub.py --traces --soc 910B --json
python scripts/query_hub.py --rules --json
```

## 已证实 910B 红线

| ID | 来源 | 类别 / 性质 | SoC / CANN | 禁忌与安全替代 | 实测复现与来源 |
| --- | :---: | --- | --- | --- | --- |
| `RL-COMM-001` | `public_verified` | `illegal_access_oom` / `hw_isa_law` | 910B, 910B2, Atlas-A2 · `9.0.0+` | **禁**：在 A2 上假设存在非公开私有 HCCL 窗口布局；或在图捕获路径传入 CPU 上的可选 bias 占位 tensor<br>**替**：通过 Mc2InitTiling 初始化公共 AscendC::Hccl 并调用 GetWindowsInAddr()，采用生产者持有的带 tag 计数发布避免陈旧值；所有可选 bias 占位 tensor 必须位于 NPU 设备上 | PR-13426 在 910B/910B2 A2 实测修复：切换公共 HCCL 初始化 + producer-owned tagged count + NPU 端占位 bias 后通过 Eager 与图捕获验证（[PR-13426.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/11-community-w8a8-fused-moe-a2-pr-13426/docs/PR-13426.md)，2026-12） |
| `RL-TILING-001` | `public_verified` | `illegal_access_oom` / `version_bug` | 910B, Atlas-A2 · `9.2.0.B020` | **禁**：在无符号整型上不判断大小关系直接做 head - tail 差值比较<br>**替**：先比较大小再作差或转为有符号整型后再比较差值 | cann/ops-nn!10720（MR-10720，910B CANN 9.2.0.B020）实测定位并修复该无符号下溢缺陷（[MR-10720.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/34-matmul/docs/MR-10720.md)，2026-12） |
| `RL-NAN-001` | `public_verified` | `precision_wa` / `hw_isa_law` | 910B, Atlas-A2 · `9.0.0+` | **禁**：在未校验分母非零的情况下对 softmax 分子/分母执行直接除法<br>**替**：将所有 6 个分母中的零值安全替换为 1.0f，使零有效 KV 行输出严格为 0 且不影响非零分母 | vllm-ascend#27655 在 arch22 Sparse FlashDecode MLA split-merge 核证实并修复 6 处未保护分母导致的 NaN（[27655](https://github.com/vllm-project/vllm-ascend/pull/27655)，2026-12） |
| `RL-B4-REDUCE-001` | `first_party` | `precision_wa` / `hw_isa_law` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1+` | **禁**：对单次 WholeReduceSum 传入 repeatTimes >= 256<br>**替**：分块循环保证每次 repeatTimes <= 255，或改用 halving_fold_fp32（L=16384 实测 2.79 µs 精确输出 16384.00）或 ReduceSum<float>（3.93 µs 精确输出 16384.00） | 910B4 CANN 9.2.1 MB-17 实测：L=4096 (reps=64) 输出 4096.00（vec=0.341 µs），L=16384 (reps=256) 静默返回 4096.00（vec=0.096 µs）；同输入 halving_fold_fp32 返回 16384.00（[benchmarks/910b4_microbench/MB-17/results.csv](benchmarks/910b4_microbench/MB-17/results.csv)，2026-12） |
| `RL-B4-AIC-001` | `first_party` | `compiler_bug_wa` / `hw_isa_law` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1+` | **禁**：假设 910B4 AIC 核具备直接 L1 -> GM 通用写回 DataCopy 指令<br>**替**：通用读写搬运保留在 AIV（UB 192 KiB, 40 cores），AIC 仅用于只读 GM -> L1 或 Matmul/FixPipe 计算写回路径（MIX_AIC） | 910B4 CANN 9.2.1 MB-08 实测验证：AIC-only 仅支持 GM -> L1 只读（64 MB hot=19.021 µs），通用读写由 AIV 40 核（64 MB hot=145.282 µs）或 MIX 协同承担（[benchmarks/910b4_microbench/MB-08/results.csv](benchmarks/910b4_microbench/MB-08/results.csv)，2026-12） |
| `RL-B4-MSPROF-001` | `first_party` | `compiler_bug_wa` / `version_bug` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **禁**：在自动化评测脚本中无兜底假设 MIX_AIV_1_0 必定生成 op_summary_*.csv<br>**替**：解析脚本对 op_summary 缺失做异常捕获并结合 task_time_*.csv / 运行期计时兜底，或对比 AIV_ONLY / MIX_AIC_1_2 的完整 PMU 报表 | 910B4 CANN 9.2.1 MB-01 实测：MIX_AIV_1_0 精度 VERIFY=PASS 但 PipeUtilization 无 op_summary_*.csv，同批次 AIV_ONLY / AIC_ONLY / MIX_AIC 均完整产出 49 行汇总（[benchmarks/910b4_microbench/MB-01/results.csv](benchmarks/910b4_microbench/MB-01/results.csv)，2026-12） |

## 实测正例经验（L1）

| ID | 来源 | SoC / CANN | 条件 $c$ 与策略 $s$ | 实测证据 $e$ 与链接 |
| --- | :---: | --- | --- | --- |
| `KS-CAST-001` | `public_verified` | 910B2, Atlas-A2 · `9.0.0+` | **c**：causal_conv1d 反复在低精度与 FP32 间重复 cast，且 dim=6144 等宽度在 tile=4096 时产生 4096+2048 偏斜尾块<br>**s**：将输入改为 FP32 cast-once 环形缓存复用，同时将 MAX_DIM_TILE_SIZE 从 4096 调整为 3072（使 dim=6144 均分为 3072+3072） | PR-10507 在 910B2 48 个配置实测：总设备耗时 53,427.6 -> 42,704.5 µs（1.251x），峰值单配置 6,721.4 -> 4,674.3 µs（1.438x），结果 bit-exact（[PR-10507.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/05-community-causal-conv1d-cast-once-a2/docs/PR-10507.md)，2026-12） |
| `KS-DMA-005` | `public_verified` | 910B, Atlas-A2 · `9.0.0+` | **c**：GDN 投影输出连续 BF16/FP16 token-major [Q0 K0 V0]... 且 Q/K/V 宽度满足 32B DMA 对齐，原路径发射 3 次 copy + 1 次 concat<br>**s**：以单 AIC-only RearrangeQkvDma Ascend C 核按行分核并用 DataCopy 直接搬至连续 Q/K/V 输出区，宿主端零额外核构造 view | PR-16262 实测（BF16 q=k=1024, v=3072）：Eager 1.693x-1.942x（1024 tok: 138.0890 -> 71.1210 µs），NPU Graph 2.116x-3.379x（1024 tok: 43.9480 -> 13.0058 µs）；2x910B 吞吐 204.34 -> 209.40 tok/s（+2.48%）（[PR-16262.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/06-community-gdn-qkv-dma-a2-a3/docs/PR-16262.md)，2026-12） |
| `KS-MIX-001` | `public_verified` | 910B, Atlas-A2 · `9.0.0+` | **c**：Gated DeltaNet 等结构存在连续 QKV 搬运与 gating 计算拆分多次 launch 的显著调度与访存开销<br>**s**：采用 MIX_AIC_1_2 异构核，在单次 launch 内由 AIC 并行执行 QKV DMA、AIV 执行 GDN gating 计算 | PR-16895 实测：Eager 提速 2.67x-3.69x（1024 tok 从 364.5 -> 98.8 µs），Graph replay 提速 2.85x-3.22x（1 tok 从 13.12 -> 4.60 µs），端到端吞吐 +3.16%、TPOT -3.34%（[PR-16895.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/07-community-gdn-qkv-gating-fusion-a2-a3/docs/PR-16895.md)，2026-12） |
| `KS-SYNC-002` | `public_verified` | 910B2, Atlas-A2 · `9.0.1` | **c**：融合量化算子（如 INT8 GroupedMatmulSwigluQuantWeightNZ）内部存在过宽的全局 PIPE_ALL 屏障阻塞无关流水<br>**s**：仅做 +7/-6 行最小改动，将 PIPE_ALL 精确收敛为 PIPE_V 配合 V_S/S_V 事件同步，保持字节级等价 | PR-15725 在 910B2 CANN 9.0.1 上对 [16384,2048]x[2048,1536] 做平衡配对 A/B 实测：373.094 -> 364.210 µs（-2.36%，6/6 配对全胜，对照组仅 -0.04%），byte-exact（[PR-15725.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/08-community-gmm-nz-scale-sync-a2/docs/PR-15725.md)，2026-12） |
| `KS-DMA-004` | `public_verified` | 910B3, Atlas-A2 · `9.0.0` | **c**：矩阵行数较大但列数很小（n < 8），逐行 DataCopy 产生大量碎事务且 MTE2/MTE3 占比极高<br>**s**：将逐行搬运合并为带 stride 的批量突发 DMA，同时保持矩阵行向量化处理 | 14-contest-mhc-sinkhorn-a2 在 910B3 CANN 9.0.0 实测：mte2/mte3 降低 54% / 68%，1024x6 从 40.83 -> 33.49 µs（-18.0%），1024x4 从 36.37 -> 33.60 µs（-7.6%；较标量 3,048.97 µs 向量化后 28.4 µs 约 107x）（[mhc_sinkhorn_optimization.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/14-contest-mhc-sinkhorn-a2/docs/mhc_sinkhorn_optimization.md)，2026-12） |
| `KS-CUBE-002` | `public_verified` | 910B, Atlas-A2 · `9.2.0.B020` | **c**：mat_mul_v3 在 sc_splitk_al1_fullload 小 M（M=32/64）路径下，B 矩阵污染 L2 且 baseN=512 挤压 baseK 至 32<br>**s**：对复用的 A 矩阵开启 L2 CacheHint、对低复用 B 矩阵关闭 L2，并约束 baseN 防止 baseK 被压缩到 32 | MR-10720 在 910B CANN 9.2.0.B020 实测：ATK 平均加速 +19%，且无回退用例（[MR-10720.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/34-matmul/docs/MR-10720.md)，2026-12） |
| `KS-B4-LAUNCH-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **c**：独立上下文重复调用极小核（empty/32B），需要压低冷启动 first 或热态 hot 延迟<br>**s**：理解并利用 40 核 I-Cache 轮转周期 40/gcd(40,b)；极小载荷优先评估小 BlockDim 或 MIX_AIC 发射路径 | 910B4 CANN 9.2.1 MB-01 实测：empty_aiv bd=40 冷启 first=9.02 µs（关闭 PMU 9.42 µs）vs 热态 hot=2.32 µs（2.14 µs off，3.89x-4.40x 冷罚）；bd=8 呈 5 步阶跃（4.12->3.78->1.30->1.14 µs）；copy32_mix_aic 热态 bd=4 仅 0.52 µs、bd=20 仅 0.68 µs（[benchmarks/910b4_microbench/MB-01/results.csv](benchmarks/910b4_microbench/MB-01/results.csv)，2026-12） |
| `KS-B4-HDR-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **c**：Dynamic TensorList 类算子在核函数入口执行 header + header[0]/sizeof(L) 依赖冷 GM 读取<br>**s**：将头部偏移计算上移至 Host，核函数直接从紧凑 tiling 字段读取预计算偏移 | 910B4 CANN 9.2.1 MB-04 ABBA 交替实测（bd=40）：32B 从 3.37 -> 2.10 µs（-37.7%），4KB 从 3.80-3.83 -> 2.57-2.58 µs（-32.6%），64KB 从 3.82 -> 2.55-2.56 µs（-33.0%，scalar 1.75->0.85 µs），1MB 从 4.11-4.12 -> 2.86-2.87 µs（-30.6%）（[benchmarks/910b4_microbench/MB-04/results.csv](benchmarks/910b4_microbench/MB-04/results.csv)，2026-12） |
| `KS-B4-ROOF-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **c**：1D 连续 GM->UB->GM 拷贝需按总字节数选择最优 BlockDim 与 DataCopy/DataCopyPad<br>**s**：按实测甜点表动态选核：<=4KB 用 bd=1，32-64KB 用 bd=4，256KB 用 bd=8，1MB 用 bd=20，4-16MB 用 bd=40；超过 L2 容量（双向 2xD > 96 MiB）时关注 HBM 带宽墙（20 核优于 40 核） | 910B4 CANN 9.2.1 MB-05 实测：4KB bd=1 hot=1.16 µs，64KB bd=4 1.45 µs，1MB bd=20 2.601 µs，16MB bd=40 DataCopy 11.391 µs（2,945.7 GB/s L2），64MB bd=20 171.664 µs（781.86 GB/s）vs bd=40 194.264 µs（690.9 GB/s）（[benchmarks/910b4_microbench/MB-05/results.csv](benchmarks/910b4_microbench/MB-05/results.csv)，2026-12） |
| `KS-B4-PIPE-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **c**：64 MB 大载荷 40 核双/多缓冲搬运或搬运+计算流水设计<br>**s**：优先采用 depth=2（80-96 KiB/槽）避免过度切碎单次突发；无需为多槽事件 ID 轮换增加复杂控制逻辑 | 910B4 CANN 9.2.1 MB-07 实测（64 MB, bd=40）：d=2 80K 139.263 µs（963.77 GB/s）/ d=2 96K EVENT0 139.363 µs（963.08 GB/s）vs d=6 32K 141.793 µs（946.58 GB/s, +1.8%）；d=2 EVENT0 vs per_slot 139.363 vs 139.803 µs（差 0.32%）（[benchmarks/910b4_microbench/MB-07/results.csv](benchmarks/910b4_microbench/MB-07/results.csv)，2026-12） |
| `KS-B4-REORDER-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **c**：非对齐多行拼接在 1D MTE2 读入 UB 后需选择片上重排原语再 1D MTE3 写出<br>**s**：优先选用 GatherMask<u16> 或 Copy+Or 拼缝；次选 4B 对齐 Gather<u32>；避免逐行 Adds 滑动偏移的 Gather<u16> | 910B4 CANN 9.2.1 MB-09 独立重测（f16_r3001_416B, 64 rows, 26,624 B）：gathermask_u16 1.82 µs（41.50 GB/s, 27.67 B/cyc）> copy_or_stitch 1.73 µs（37.39 GB/s, 24.93 B/cyc）> gather_u32_pre 2.48 µs（20.45 GB/s）> transdata_5hd 2.64 µs（10.42 GB/s）> gather_u16_pre 5.83 µs（9.19 GB/s）> gather_u16_adds 7.47 µs（4.24 GB/s）（[benchmarks/910b4_microbench/MB-09/results.csv](benchmarks/910b4_microbench/MB-09/results.csv)，2026-12） |
| `KS-B4-U8-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **c**：uint8/int8 字节级非对齐拼接无法直接用 uint16/uint32 Gather 处理<br>**s**：改用 And/Or 字节掩码拼缝，避免 u8->f16->Gather->u8 两次 Cast 与翻倍 UB 占用 | 910B4 CANN 9.2.1 MB-09 实测（u8_8192B）：u8_or_byte_mask_stitch hot=2.81 µs（8.13 GB/s, aiv_vec=0.132 µs）vs u8_cast_gather_cast hot=4.39 µs（4.04 GB/s, aiv_vec=1.102 µs），吞吐 2.01x（[benchmarks/910b4_microbench/MB-09/u8_byte_path.csv](benchmarks/910b4_microbench/MB-09/u8_byte_path.csv)，2026-12） |
| `KS-B4-BANK-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **c**：片上 UB 多行/多段步长接近 32B 的 2 的幂次倍数（512/1024/2048/4096 B），使用 TransDataTo5HD<half> 或 Gather<br>**s**：对 TransDataTo5HD 将 UB 行步长 pad 1 个 32B 改为奇数倍（如 512->544, 1024->1056）；对 4B 对齐数据优先使用 Gather<u32> | 910B4 CANN 9.2.1 MB-10 实测：TransDataTo5HD 偶数倍（512/1024/2048/4096 B）aiv_vec=1.805-1.808 µs vs 奇数倍（544/1056/2080/4128 B）aiv_vec=1.224 µs（精确 +47.5%-47.7% 冲突惩罚）；Gather<u32> vec=7.791 µs vs Gather<u16> 15.548-15.554 µs（精确 2.00x，无奇偶差）（[benchmarks/910b4_microbench/MB-10/results.csv](benchmarks/910b4_microbench/MB-10/results.csv)，2026-12） |
| `KS-B4-MPTR-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **c**：多路输入（ConcatD 等 n=16..128）在 loops=16 多波次循环内反复索引指针表<br>**s**：n<=64 时在循环外 hoist 到局部数组（优于 direct_gm 与 UB 预取）；n>=128 时警惕寄存器/标量悬崖，改分批处理 | 910B4 CANN 9.2.1 MB-11 实测（loops=16）：n=64 hoist_local 12.67 µs vs direct_gm 19.83 µs（-36.1%）vs ub_prefetch 23.252 µs；n=128 全部陡增至 194.183-213.734 µs（较 n=64 飙升约 15.3x）（[benchmarks/910b4_microbench/MB-11/results.csv](benchmarks/910b4_microbench/MB-11/results.csv)，2026-12） |
| `KS-B4-SPLIT-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **c**：多路输入拼接/重排面临按行切分（row split）还是按输入组切分（col_group）的决策<br>**s**：优先按行分核保证每核写出连续区间并最大化输出合并 | 910B4 CANN 9.2.1 MB-12 实测（5 组 shape 全胜）：rows=3072 bd=40 下 row 3.13 µs vs col_group 38.83 µs（快 12.41x）；rows=256 bd=40 下 2.81 vs 6.69 µs（2.38x）；rows=16 bd=4 下 1.39 vs 1.97 µs（1.42x）（[benchmarks/910b4_microbench/MB-12/results.csv](benchmarks/910b4_microbench/MB-12/results.csv)，2026-12） |
| `KS-B4-ATOM-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **c**：中等载荷（4 KB/core FP32）多核（k=1..40）结果需要跨核累加到同一输出区<br>**s**：优先直接用硬件 SetAtomicAdd<float> 单核完成，避免两阶段 Workspace 的额外 kernel launch 与二次读入开销 | 910B4 CANN 9.2.1 MB-16 实测（精确校核 atom_ok=1, ws_ok=1）：k=40 atomic_all_fp32 hot=3.34 µs（exact=640.0）vs ws_write+ws_reduce=2.73+4.17=6.90 µs（单核快 2.07x）；全冲突相对无冲突（2.78 µs）仅 +0.56 µs（+20.1%）（[benchmarks/910b4_microbench/MB-16/results.csv](benchmarks/910b4_microbench/MB-16/results.csv)，2026-12） |
| `KS-B4-REDUCE-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **c**：单核对长度 L=64..16384 的 FP32/FP16 向量执行片上规约求和<br>**s**：FP32 大长度优先采用手写折半 Add + WholeReduceSum（保证单次 reps<=255）压低端到端延迟；FP16 树形规约在大长度上须结合具体输入分布验收精度 | 910B4 CANN 9.2.1 MB-17 实测：L=4096 halving_fold_fp32 1.78 µs vs reduce_fp32 2.87 µs（快 1.61x）；L=16384 halving_fold_fp32 2.79 µs vs reduce_fp32 3.93 µs（快 1.41x）；16384x1.0 下 reduce_fp16 输出精确 16384.00（树形规约未触 2048.0 顺序饱和）（[benchmarks/910b4_microbench/MB-17/results.csv](benchmarks/910b4_microbench/MB-17/results.csv)，2026-12） |

## 已证伪反例与踩坑（L1）

| ID | 来源 | SoC / CANN | 证伪对象 / 条件 $c$ 与避坑策略 $s$ | 实测反例证据 $e$ 与链接 |
| --- | :---: | --- | --- | --- |
| `KS-MYTH-002` | `public_verified` | 910B3, Atlas-A2 · `9.0.0` | **反例证伪：“删掉 PipeBarrier<PIPE_V> 能消除小 Batch Scalar 开销”**<br>**c**：小 Batch 算子观测到 Task - aiv 约 2.8-3.4 µs 时，企图靠狂删 PIPE_V 屏障压低延迟<br>**s**：禁止无收益删除同步屏障引入正确性风险；应将主矛盾转回启动底噪或算子融合 | 14-contest-mhc-sinkhorn-a2 实测（910B3, CANN 9.0.0）：删光每 pass 全部 62 个 PipeBarrier<PIPE_V> 仅省 0.14 µs/pass（2.26 ns/barrier），Scalar 收益为 0；Task - aiv（2.8-3.4 µs）属于硬件/调度启动底噪（[mhc_sinkhorn_optimization.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/14-contest-mhc-sinkhorn-a2/docs/mhc_sinkhorn_optimization.md)，2026-12） |
| `KS-MYTH-003` | `public_verified` | 910B3, Atlas-A2 · `9.0.0` | **反例证伪：微秒级小 Case 的核内微调突破不了 87%-91% 循环外开销与 5%-8% OJ 噪声**<br>**c**：单算子延迟落入 2-5 µs 极小区间且 OJ 单次评测仅依据总耗时打分<br>**s**：禁止在任务循环内追逐亚微秒波动或把 ±0.32 分误判为优化收益；自定义核也须校验大 token 区间是否反退化 | 13-contest-mhc-expand-a2 实测：c1（2.24 µs）/ c5（2.57 µs）的实际 task-loop 工作量 W 仅 0.55 µs，87%-91%（4.16-4.36 µs）在 task loop 之外；同二进制 OJ 波动达 5%-8%（±0.32 分）（[mhc_expand_optimization.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/13-contest-mhc-expand-a2/docs/mhc_expand_optimization.md)，2026-12） |
| `KS-MYTH-004` | `public_verified` | 910B, 910B2, Atlas-A2 · `9.0.0+` | **反例证伪：“Eager 模式提速 = Graph 模式必提速”**<br>**c**：仅在 Eager 模式下测得融合/通信算子显著提速便直接上线 Graph 模式部署<br>**s**：必须对目标运行模式（Eager / Graph）与端到端精度指标（NLL/PPL）分别实测验收 | PR-13426（dispatch_ffn_combine W8A8 MoE）实测：Eager 端到端吞吐 +3.77% 到 +15.91%（MoE 延迟降 52%-55%），但在 Graph 模式下退化 -0.01% 到 -3.71%，且伴随 GSM8K NLL +0.02856 / PPL +2.90%（[PR-13426.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/11-community-w8a8-fused-moe-a2-pr-13426/docs/PR-13426.md)，2026-12） |
| `KS-B4-SWITCH-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **反例证伪：将多个独立小核热路径塞进单个 switch 导致热态退化 +13% 且 I-Cache Miss 翻倍**<br>**c**：为减少符号数量而把多分支热路径合并进单一 switch 大核函数<br>**s**：热路径保持独立紧凑小核函数，避免增大函数体积与指令 cache miss | 910B4 CANN 9.2.1 MB-02 ABBA 交替实测：standalone_A1/A2 hot=2.52/2.60 µs（icache_miss 0.260/0.209）vs merged_B1/B2 hot=2.91/2.86 µs（icache_miss 0.415/0.422，慢 +12.7%）（[benchmarks/910b4_microbench/MB-02/results.csv](benchmarks/910b4_microbench/MB-02/results.csv)，2026-12） |
| `KS-B4-TILING-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **反例警示：40 核同时 DataCopyPad 整块读取 8-12 KB TilingData 导致 aiv_mte2 跳涨 3.77x**<br>**c**：40 个核同时对同一块 >=8 KB 的 GM Tiling buffer 发起整块 DataCopyPad<br>**s**：Tiling 仅含标量热字段时直接标量读前 16-64 B（scalar_16B 在 12 KB 下仍稳守 2.50 µs），避免整块 DMA 争抢 | 910B4 CANN 9.2.1 MB-03 实测（bd=40）：dcp_full 在 4 KB 前 aiv_mte2=0.106-0.133 µs（hot=2.58-2.74 µs），到 8 KB 跳至 0.459 µs、12 KB 跳至 0.4875 µs（3.77x，hot=3.04 µs）；同尺寸 scalar_16B 恒为 2.50 µs（[benchmarks/910b4_microbench/MB-03/results.csv](benchmarks/910b4_microbench/MB-03/results.csv)，2026-12） |
| `KS-B4-DCP-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **反例警示：2D DataCopyPad 小块非对齐导致 MTE3 暴跌 375.8x、MTE2 32B 暴跌 25.6x**<br>**c**：在 40 核上用 2D DataCopyPad（4 MB, stride=0）以 blockLen < 32B 做 MTE3 写出，或以 blockLen <= 128B 做 MTE2 读入<br>**s**：改为 1D 连续读入 UB -> 片上重排拼缝 -> 1D 连续写出 GM；MTE3 最小对齐 32B、MTE2 理想突长达 512B+ | 910B4 CANN 9.2.1 MB-06 实测（4 MB, st=0）：MTE3 bl=4B 高达 1,195.134 µs（375.83x）、bl=16B 190.734 µs（59.98x）、bl=30B 96.712 µs（30.41x）-> bl=32B 骤降至 3.36 µs（1.06x）；MTE2 bl=32B 为 81.351 µs（25.58x，isPad=1 达 107.491 µs / 33.80x），bl=512B 恢复至 3.22 µs（1.01x）（[benchmarks/910b4_microbench/MB-06/results.csv](benchmarks/910b4_microbench/MB-06/results.csv)，2026-12） |
| `KS-B4-RAWPTR-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **反例证伪：“__ubuf__ 裸指针标量循环能绕开 GetValue/SetValue 提速”**<br>**c**：企图用 __ubuf__ uint32_t* 裸指针循环代替 LocalTensor::GetValue/SetValue 做片上重排<br>**s**：禁止用标量循环做大块片上数据搬运重排；改用向量原语 GatherMask / Copy+Or / Gather<u32> | 910B4 CANN 9.2.1 MB-09 独立重测（f16_r3001_416B, 26,624 B）：raw_ptr_u32 103.023 µs vs getset_u32 103.222 µs（同为 0.26 GB/s / 0.17 B/cyc，零加速，较 copy_or_stitch 1.73 µs 慢 59.5x）；全大 Shape 均稳定锁死 0.26 GB/s（[benchmarks/910b4_microbench/MB-09/results.csv](benchmarks/910b4_microbench/MB-09/results.csv)，2026-12） |
| `KS-B4-SPILL-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **反例警示：AICore 核内局部栈数组 >= 512 B 触发寄存器溢出悬崖，Scalar 暴涨 5.17x**<br>**c**：在核函数循环内声明较大的局部数组（如 GlobalTensor[k] / uint32_t[k]）<br>**s**：将局部数组严格控制在 < 256 B；超大索引/指针表改放 UB 并批量预取或分批处理 | 910B4 CANN 9.2.1 MB-14 实测：aiv_scalar 随数组字节数 0B=1.532 µs, 16B=2.195 µs, 64B=2.576 µs, 128B=3.045 µs, 256B=3.681 µs -> 512B 骤跳至 19.006 µs（较 256B 跳升 5.17x，较 0B 飙升 12.4x）（[benchmarks/910b4_microbench/MB-14/results.csv](benchmarks/910b4_microbench/MB-14/results.csv)，2026-12） |
| `KS-B4-CANN921-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **反例警示：不得把 CANN 9.1.0 的 noinline WA 与非对齐 DataCopy 崩溃盲目外推至 9.2.1**<br>**c**：在 CANN 9.2.1 上未经复现即假设 __attribute__((noinline)) 或 +16B 非对齐 GM DataCopy 必然触发 9.1.0 的 WA/507035<br>**s**：所有 version_bug 红线必须锁定具体 CANN 版本并在升级环境后重跑探针核验 | 910B4 CANN 9.2.1 MB-15 实测：__attribute__((noinline)) 冷热路径均为 PASS（hot 2.79 vs inline 2.71 µs, +3.0%）；GM +16B 非对齐 DataCopy 返回 rc=0 且 exact_offset16=1；单核字节拷贝跨 6 宽度带 128B 0xA5 保护区全部 PASS（[benchmarks/910b4_microbench/MB-15/results.csv](benchmarks/910b4_microbench/MB-15/results.csv)，2026-12） |
| `KS-B4-FSHARE-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 · `9.2.1` | **反例警示：40 核并行写相邻 GM 地址时 pitch < 256 B 触发严重 False Sharing（最高慢 10.13x）**<br>**c**：40 个核各自反复写 GM 中相邻的小输出槽位（无论写宽是 4B、16B、32B、64B 还是 128B）<br>**s**：跨核独立写缓冲的每核 stride/pitch 至少对齐至 256 B（理想 512 B），或在片上聚合并通过大块对齐输出减少写争抢 | 910B4 CANN 9.2.1 MB-18 实测（40 核 x 256 iters，延迟 100% 由 pitch 决定）：p=4B 413.838 µs（10.13x），p=16B 330.387-330.516 µs（8.09x），p=32B 168.554-168.794 µs（4.13x），p=64B 95.072-95.232 µs（2.33x），p=128B 51.50-51.83 µs（1.27x）-> p=256B 40.762-40.892 µs（1.00x）（[benchmarks/910b4_microbench/MB-18/results.csv](benchmarks/910b4_microbench/MB-18/results.csv)，2026-12） |

## 真机实测轨迹

### `TRACE-910B3-SINKHORN-001` — mhc_sinkhorn（910B3）标量 3,048.97 µs -> 向量 28.16 µs 与跨步 DMA/屏障证伪轨迹
- **环境**：910B3, Atlas-A2 · CANN `9.0.0` · `public_verified` · 核验：`2026-12` · 来源：[mhc_sinkhorn_optimization.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/14-contest-mhc-sinkhorn-a2/docs/mhc_sinkhorn_optimization.md)
- **基线**：初始标量实现耗时 3,048.97 µs
- **最终结果**：主路径逐步降至 28.16 µs（约 108x）；n<8 跨步 DMA 将 1024x6 从 40.83 -> 33.49 µs（-18.0%），mte2/mte3 降 54%/68%
  - Step 1（保留）：标量 3,048.97 µs -> step-4 116.96 µs -> step-5 37.41 µs -> step-6a 31.05 µs -> step-6b 28.16 µs
  - Step 2（保留）：step-7 对 n<8 用跨步突发 DMA 替代逐行搬运，mte2/mte3 -54%/-68%，1024x6 40.83 -> 33.49 µs（-18.0%），1024x4 36.37 -> 33.60 µs（-7.6%）
  - Step 3（证伪）：删光每 pass 全部 62 个 PipeBarrier<PIPE_V> 仅省 0.14 µs/pass（2.26 ns/barrier），Scalar 收益为 0；确认 Task - aiv（2.8-3.4 µs）为启动底噪

### `TRACE-910B4-MICROBENCH-001` — Ascend 910B4（CANN 9.2.1）MB-01..MB-18 完整 18 项微基准实测与自纠审计轨迹
- **环境**：Ascend910B4, 910B4, 910B, Atlas-A2 · CANN `9.2.1` · `first_party` · 核验：`2026-12` · 来源：[benchmarks/910b4_microbench/ENV_PROBE.txt](benchmarks/910b4_microbench/ENV_PROBE.txt)
- **基线**：V9 仅含公开二手数据且混杂非 910B 架构；缺乏 910B 底层启动、2D DataCopyPad、UB 重排、Bank 冲突、栈溢出与 False Sharing 一手 CSV
- **最终结果**：完成 18/18 项微基准与 ENV_PROBE.txt（共 20 份原始文件归档至 benchmarks/910b4_microbench/），检出 3 项一手红线（WholeReduceSum reps=256 回绕 4x、DAV_2201 无 L1->GM DataCopy、MIX_AIV_1_0 msprof 无 op_summary）
  - Step 1（环境锁定）：确认实测机为 Ascend910B4 (NpuArch=2201, 20 AIC / 40 AIV, 32 GiB HBM, 96 MiB L2, 192 KiB UB, 512 KiB L1, 1.5 GHz) + CANN 9.2.1，绝不混标为 910B3 或 9.1.0
  - Step 2（组 A/B/C 测绘）：完成 MB-01..MB-10；发现 MB-09 初版多 shape 混跑导致行标签偏移，立即改为每 shape 独立一次 msprof 重测全 8 shape（60 行，揭示 raw_ptr_u32==getset_u32 均锁死 0.26 GB/s）
  - Step 3（组 D/E 与自纠）：修复 MB-16 循环交织导致的 slice 缺失（分离循环重跑 36 行全 PASS，atom_ok=1, ws_ok=1）；在 MB-17 捕获 WholeReduceSum repeatTimes=256 静默返回 4096.00（4x 错误）；在 MB-18 锁定 256B False Sharing 边界（4B pitch 413.84 µs vs 256B 40.84 µs，差 10.13x）

## 真机实测硬件边界

| ID | 来源 | SoC | 维度 | 实测值 | 测量上下文与来源 |
| --- | :---: | --- | --- | --- | --- |
| `HW-910B3-LAUNCH-001` | `public_verified` | 910B3, Atlas-A2 | `launch_floor` | 2.8-3.4 µs (Task-AIV); 4.16-4.36 µs outside task loop (87%-91% on c1=2.24 µs / c5=2.57 µs) | CANN 9.0.0 赛题 mhc_sinkhorn 与 mhc_expand 实测分解；c1/c5 实际 task-loop 工作量仅 0.55 µs（[mhc_expand_optimization.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/13-contest-mhc-expand-a2/docs/mhc_expand_optimization.md)，2026-12） |
| `HW-910B3-BARRIER-001` | `public_verified` | 910B3, Atlas-A2 | `sync_cost` | 2.26 ns/barrier (0.14 µs/pass across 62 PIPE_V barriers; 0 µs Scalar impact) | 910B3 CANN 9.0.0 mhc_sinkhorn 消融实验：移除每 pass 全部 62 个 PIPE_V 屏障前后对照（[mhc_sinkhorn_optimization.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/14-contest-mhc-sinkhorn-a2/docs/mhc_sinkhorn_optimization.md)，2026-12） |
| `HW-910B3-NOISE-001` | `public_verified` | 910B3, Atlas-A2 | `eval_noise` | 5%-8% latency variance (±0.32 score) | 910B3 CANN 9.0.0 mhc_expand 同一份二进制重复提交线上评测的实测波动区间（[mhc_expand_optimization.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/13-contest-mhc-expand-a2/docs/mhc_expand_optimization.md)，2026-12） |
| `HW-910B4-SPEC-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 | `compute_sram` | 20 AIC / 40 AIV (NpuArch=2201, 1.5 GHz); 32 GiB HBM; 96 MiB L2; 512 KiB L1; 192 KiB UB; bisheng clang 15.0.5 | Ascend910B4.ini + npu-smi 25.5.1 + CANN 9.2.1 (V100R001C12SPC002B201) 环境探针直读（[benchmarks/910b4_microbench/ENV_PROBE.txt](benchmarks/910b4_microbench/ENV_PROBE.txt)，2026-12） |
| `HW-910B4-LAUNCH-MATRIX-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 | `launch_floor` | empty_aiv bd=40: first=9.02 µs (9.42 µs off) / hot=2.32 µs (2.14 µs off); empty_aiv bd=8: hot=1.22 µs (0.94 µs off); copy32_mix_aic bd=4: hot=0.52 µs | 910B4 CANN 9.2.1 独立上下文 repeat=16；PipeUtilization 引入约 +0.18-0.44 µs 空核采集底噪，并观测到 40/gcd(40,b) I-Cache 阶跃（[benchmarks/910b4_microbench/MB-01/results.csv](benchmarks/910b4_microbench/MB-01/results.csv)，2026-12） |
| `HW-910B4-KEYS-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 | `compile_icache` | compile 7.004 s -> 11.187 s (+59.7%); bin 377,512 B -> 559,600 B; .text 109,812 B -> 116,980 B (+7.0 KiB); hot 2.45 -> 2.50 µs | 910B4 CANN 9.2.1 MB-02 固定 32B 拷贝核编译 {1,4,8,16,32,48} 个独立模板 Key（均未跨 2 KiB 单函数页）（[benchmarks/910b4_microbench/MB-02/results.csv](benchmarks/910b4_microbench/MB-02/results.csv)，2026-12） |
| `HW-910B4-TILING-CLIFF-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 | `tiling_bandwidth` | dcp_full bd=40 aiv_mte2: 0.106-0.133 µs (8 B-4 KB) -> 0.459 µs (8 KB) -> 0.4875 µs (12 KB, 3.77x); scalar_16B flat 2.50 µs | 910B4 CANN 9.2.1 MB-03 SetDataSize 8 B..12,288 B 扫描，对比 scalar_16B 与 DataCopyPad 整块读入（[benchmarks/910b4_microbench/MB-03/results.csv](benchmarks/910b4_microbench/MB-03/results.csv)，2026-12） |
| `HW-910B4-BW-ROOF-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 | `bandwidth_roof` | L2 (16 MB, bd=40): 2,945.7 GB/s (11.391 µs); HBM (64 MB, d=2 UB 80K/96K): 963.08-963.77 GB/s (139.263-139.363 µs) | 910B4 CANN 9.2.1 MB-05（单次直搬）与 MB-07（40 核流水深度 d=1..6）；双向 2x16 MB=32 MB 命中 96 MiB L2，2x64 MB=128 MB 溢出至 HBM（[benchmarks/910b4_microbench/MB-07/results.csv](benchmarks/910b4_microbench/MB-07/results.csv)，2026-12） |
| `HW-910B4-SYNC-LATENCY-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 | `sync_cost` | PIPE_MTE2=2.112 ns (3.17 cycles), S_MTE3=2.239 ns, MTE3_MTE2=2.659 ns, PIPE_MTE3=2.675 ns, V_MTE3=2.689 ns, MTE2_V=2.708 ns, MTE2_MTE3=2.709 ns, S_V=2.807 ns, PIPE_V=3.873 ns, PIPE_ALL=4.107 ns, MTE2_S=4.537 ns, V_S=4.545 ns | 910B4 CANN 9.2.1 MB-13 单核连续 1,000 次空依赖循环（1.5 GHz）；作为对照组 volatile noop_loop=6.737 ns（[benchmarks/910b4_microbench/MB-13/results.csv](benchmarks/910b4_microbench/MB-13/results.csv)，2026-12） |
| `HW-910B4-SPILL-CLIFF-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 | `register_spill` | 0 B: 1.532 µs, 16 B: 2.195 µs, 64 B: 2.576 µs, 128 B: 3.045 µs, 256 B: 3.681 µs -> 512 B: 19.006 µs (5.17x jump) | 910B4 CANN 9.2.1 MB-14 在标准双缓冲搬运循环内加入 0..512 B 防优化局部数组，观测 aiv_scalar_us 拐点（[benchmarks/910b4_microbench/MB-14/results.csv](benchmarks/910b4_microbench/MB-14/results.csv)，2026-12） |
| `HW-910B4-L2-SECTOR-001` | `first_party` | Ascend910B4, 910B4, 910B, Atlas-A2 | `cacheline_coherency` | pitch 4B=413.838 µs (10.13x), 16B=330.387 µs (8.09x), 32B=168.554-168.794 µs (4.13x), 64B=95.072-95.232 µs (2.33x), 128B=51.50-51.83 µs (1.27x), 256B=40.762-40.892 µs (1.00x), 512B=42.24 µs | 910B4 CANN 9.2.1 MB-18 40 核 x 256 次 DataCopyPad 写；write_bytes=4/16/32/64/128 B 在相同 pitch 下耗时完全一致（[benchmarks/910b4_microbench/MB-18/results.csv](benchmarks/910b4_microbench/MB-18/results.csv)，2026-12） |

## 归档原始微基准 CSV

共归档 **20** 份云端 Ascend 910B4（`CANN 9.2.1`）一手原始文件，位于 `benchmarks/910b4_microbench/`（含 `ENV_PROBE.txt` 及 `MB-01` ~ `MB-18` 全量 CSV）。

---

> 本文件由 `python scripts/build_readme.py` 自动生成。更新数据后请运行 `python scripts/build_readme.py && python scripts/build_readme.py --self-test && python scripts/check_freshness.py --offline --json`。
