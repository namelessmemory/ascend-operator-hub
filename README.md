# Ascend Operator Empirical Hub（V7 纯实测昇腾算子调优知识库）

> **100% 纯实测原则**：本库只收录真机实测或开源/线上日志证实的数据——不含通用教材、不含纯链接目录、不含无量化证据的 `L3` 猜测。所有条目受 `scripts/build_readme.py --check` 与 `scripts/check_freshness.py --offline` 硬门禁守护。

## 目录
- [数据总览](#数据总览)
- [Agent 快速检索](#agent-快速检索)
- [已证实绝对红线](#已证实绝对红线)
- [实测正例经验](#实测正例经验)
- [已证伪反例与踩坑](#已证伪反例与踩坑)
- [真机多步消融轨迹](#真机多步消融轨迹)
- [硬件实测基线与天花板](#硬件实测基线与天花板)
- [调优元纪律（Meta-Skills）](#调优元纪律meta-skills)

## 数据总览

| 数据集 | 文件 | 条数 | 准入标准 |
| --- | --- | ---: | --- |
| 已证实绝对红线 | [data/verified_redlines.yaml](data/verified_redlines.yaml) | 10 | 实测 Bug/WA/OOM/超时/截断；`version_bug` 精确锁 CANN 版本 |
| 实测正例经验（`verified`） | [data/empirical_skills.yaml](data/empirical_skills.yaml) | 14 | 仅允许 `L1`/`L2` 量化 $\sigma=(c,s,e)$ |
| 已证伪反例（`anti_pattern`） | [data/empirical_skills.yaml](data/empirical_skills.yaml) | 9 | 仅允许 `L1`/`L2` 量化反例证据 |
| 真机多步消融轨迹 | [data/tuning_traces.yaml](data/tuning_traces.yaml) | 5 | 含前后实测数据及回滚分支 |
| 硬件实测基线 | [data/hardware_baselines.yaml](data/hardware_baselines.yaml) | 5 | 按 SKU 核实天花板与底噪 |
| 调优元纪律 | [knowledge/meta_skills.md](knowledge/meta_skills.md) | 7 | 绑定实测现象的调优闭环纪律 |

## Agent 快速检索

详见 [AGENTS.md](AGENTS.md) 与 [CONTRIBUTING.md](CONTRIBUTING.md)。核心零依赖 CLI：

```bash
# Step 0: 查询当前 SoC + CANN 的已证实绝对红线（version_bug 精确匹配版本）
python scripts/query_hub.py --redlines --soc 910B --cann 9.1.0 --json

# Step 1: 查询硬件基线与天花板
python scripts/query_hub.py --hardware --soc 910B4 --json

# Step 2: 查询实测正例、反例与多步消融轨迹
python scripts/query_hub.py --skills --soc 910C --op-class attention --json
python scripts/query_hub.py --skills --kind anti_pattern --json
python scripts/query_hub.py --traces --soc Ascend-950 --json

# Step 3: 查询调优元纪律
python scripts/query_hub.py --meta --json
```

## 已证实绝对红线

| ID | 类别 / 性质 | SoC / CANN | 禁忌与安全替代 | 实测复现与来源 |
| --- | --- | --- | --- | --- |
| `RL-COMP-001` | `compiler_bug_wa` / `version_bug` | 910B, Atlas-A2 · `9.1.0` | **禁**：在设备端冷路径函数上添加 __attribute__((noinline))<br>**替**：移除设备端冷路径的 __attribute__((noinline))，通过精简模板槽位（7-slot -> 4-slot / 2-slot）控制 .o 体积 < 32 KiB L1 I-Cache | field-tuning v37/v38 两次线上均 WA 0 分；移除该属性后恢复正常（v36 .o 压至 22.2 KiB / 26.3 KiB 生效）（`field-tuning:v37-v38`，2026-12） |
| `RL-API-001` | `illegal_access_oom` / `hw_isa_law` | 910C, Atlas-A3 · `9.0.0+` | **禁**：将 K > 65535 的 shape 直接送入标准 Ascend C Matmul API<br>**替**：Host 侧分流：K > 65535 路由至专用 AIV 兜底核（HugeKKernel），避免截断 | Atlas-A3 CANN 9.0.0 赛题实测 K=65536 / 65537 截断，增加 HugeKKernel 分支后全用例通过（[KERNEL_OPTIMIZATION_IF_ELSE.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/15-contest-quantmatmul-relu-quant-a3/docs/KERNEL_OPTIMIZATION_IF_ELSE.md)，2026-12） |
| `RL-PREC-001` | `precision_wa` / `hw_isa_law` | 910C, Atlas-A3 · `9.0.0+` | **禁**：在要求 bit 级 round-to-even 一致性的量化路径直接信任硬件向量除法 + CAST_RINT 结果<br>**替**：增加 bit 级近半整数（near-half）候选检测，仅对命中边界的元素执行 RoundedNearHalfBits 精确重算 | Atlas-A3 CANN 9.0.0 实测向量除法 + CAST_RINT 在 .5 边界与精确 round-to-even 失配，引入 RoundedNearHalfBits 修正后 bit-exact 通过（[KERNEL_OPTIMIZATION_IF_ELSE.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/15-contest-quantmatmul-relu-quant-a3/docs/KERNEL_OPTIMIZATION_IF_ELSE.md)，2026-12） |
| `RL-MEM-001` | `illegal_access_oom` / `hw_isa_law` | 910B, 910C, Atlas-A2, Atlas-A3 · `9.0.0+` | **禁**：在 aclrtSynchronizeStream 完成前释放仍被 in-flight 异步核引用的 Device 缓冲<br>**替**：确保 aclrtSynchronizeStream 完成后再释放临时缓冲，或由调用方托管生命周期 / 复用预分配工作区 | Atlas-A3 CANN 9.0.0 实测异步 Launch 后提前 aclrtFree workspace 与 padded A/B buffer 会损坏运行中核内存（[KERNEL_OPTIMIZATION_IF_ELSE.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/15-contest-quantmatmul-relu-quant-a3/docs/KERNEL_OPTIMIZATION_IF_ELSE.md)，2026-12） |
| `RL-GRAPH-001` | `precision_wa` / `version_bug` | 910C, Atlas-A3 · `8.2.RC1` | **禁**：在 CANN 8.2.RC1 下对 rotary 训练前反向同时启用 torchair 图编译<br>**替**：仅对已验证 bit-exact 的前向算子（如原地 AdamW step）启用 torchair 编译，rotary 反向保持 Eager 或自定义核 | Faster-NanoChat-Ascend 实测（910C, CANN 8.2.RC1）：torchair fwd+bwd 损坏 rotary 梯度；仅 forward 编译的 in-place AdamW 保持逐比特一致（[README.md](https://github.com/DAGroup-PKU/ResearchBoost-Agent/blob/ascend/Faster-NanoChat-Ascend/README.md)，2026-12） |
| `RL-GRAPH-002` | `precision_wa` / `version_bug` | 910C, Atlas-A3 · `8.2.RC1` | **禁**：在 torch_npu 上依赖 torch._foreach_copy_ 自动递增 Tensor._version 作为版本守卫<br>**替**：维护显式 optimizer-step epoch 计数器触发缓存失效，或显式刷新受影响引用 | Faster-NanoChat-Ascend 实测（910C, CANN 8.2.RC1）：torch._foreach_copy_ 在 torch_npu 上不更新 Tensor._version，改用显式 epoch 计数消除陈旧缓存（[README.md](https://github.com/DAGroup-PKU/ResearchBoost-Agent/blob/ascend/Faster-NanoChat-Ascend/README.md)，2026-12） |
| `RL-COMM-001` | `illegal_access_oom` / `hw_isa_law` | 910B, 910B2, Atlas-A2 · `9.0.0+` | **禁**：在 A2 上假设存在 A3 私有 HCCL 窗口布局；或在图捕获路径传入 CPU 上的可选 bias 占位 tensor<br>**替**：通过 Mc2InitTiling 初始化公共 AscendC::Hccl 并调用 GetWindowsInAddr()，采用生产者持有的带 tag 计数发布避免陈旧值；所有可选 bias 占位 tensor 必须位于 NPU 设备上 | PR-13426 在 910B/910B2 A2 实测修复：切换公共 HCCL 初始化 + producer-owned tagged count + NPU 端占位 bias 后通过 Eager 与图捕获验证（[PR-13426.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/11-community-w8a8-fused-moe-a2-pr-13426/docs/PR-13426.md)，2026-12） |
| `RL-MEM-002` | `illegal_access_oom` / `hw_isa_law` | 910C, Atlas-A3 · `8.2.RC1+` | **禁**：在 HBM 上分配并物化完整 [B, 1, 64K, 64K] 稠密布尔掩码<br>**替**：按 S_sub=1024 分块流式计算，在 UB 内用 expand_bool_mask 按块展开，将掩码内存硬性控制在 <= 64 MB | Flash-QSA-Ascend 实测（910C, CANN 8.2.RC1）：稠密 mask 占 >40 GiB 触发 AICORE_TIMEOUT (507014)；改用 S_sub=1024 UB expand_bool_mask 后 <= 64 MB 稳定运行（[README.md](https://github.com/DAGroup-PKU/ResearchBoost-Agent/blob/ascend/Flash-QSA-Ascend/README.md)，2026-12） |
| `RL-TILING-001` | `illegal_access_oom` / `version_bug` | 910B, Atlas-A2 · `9.2.0.B020` | **禁**：在无符号整型上不判断大小关系直接做 head - tail 差值比较<br>**替**：先比较大小再作差或转为有符号整型后再比较差值 | cann/ops-nn!10720（MR-10720，910B CANN 9.2.0.B020）实测定位并修复该无符号下溢缺陷（[MR-10720.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/34-matmul/docs/MR-10720.md)，2026-12） |
| `RL-SCALAR-001` | `precision_wa` / `hw_isa_law` | 910C, Atlas-A3 · `9.0.0+` | **禁**：允许 B*M*N*K > 8192 的 BatchMatmul shape 进入 Scalar 兜底路径<br>**替**：将 Scalar 分支硬性限制在 B*M*N*K <= 8192，其余全部走 Cube 路径（实测同 shape 从 11,684.7 µs 降至 29.6 µs，395x） | 12-contest-batchmatmul-maxsum-a3 实测（Atlas-A3, CANN 9.0.0）：(64,32,64,64) Scalar 分支 WA 且耗时 11,684.7 µs，切回 Cube 后通过且降至 29.6 µs（395x）（[optimal_log.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/12-contest-batchmatmul-maxsum-a3/docs/optimal_log.md)，2026-12） |

## 实测正例经验

| ID | 等级 | SoC / CANN | 条件 $c$ 与策略 $s$ | 实测证据 $e$ 与来源 |
| --- | :---: | --- | --- | --- |
| `KS-ICACHE-001` | `L1` | 910B, Atlas-A2 · `9.1.0` | **c**：单核热点循环或融合算子编译产物 .o 超过 32 KiB L1 I-Cache 容量预算<br>**s**：精简热路径模板展开与冗余分支，将关键 kernel .o 严格压缩到 32 KiB 以内（避免使用 CANN 9.1.0 下会导致 WA 的设备端 noinline） | field-tuning v36 实测：.o 压缩到 22.2 KiB / 26.3 KiB 后立竿见影提速；对比 v37/v38 对冷路径加 __attribute__((noinline)) 直接触发编译器 Bug 线上 WA 0 分（`field-tuning:v36`，2026-12） |
| `KS-TPL-001` | `L2` | 910B, Atlas-A2 · `9.1.0` | **c**：Kernel 采用过多编译期模板分支（如 7 槽位）导致 .o 膨胀、编译变慢与分发判断开销增加<br>**s**：按实际热点桶合并模板槽位，从 7-slot 收敛至 4-slot 或 2-slot，配合编译后立即核查 .o 体积与全量精度用例 | field-tuning 实测：7-slot -> 4-slot / 2-slot 显著降低二进制膨胀与调度开销，并辅助 v36 将 .o 控制在 22.2K/26.3K (< 32 KiB)（`field-tuning:slot-reduction`，2026-12） |
| `KS-CAST-001` | `L1` | 910B2, Atlas-A2 · `9.0.0+` | **c**：causal_conv1d 反复在低精度与 FP32 间重复 cast，且 dim=6144 等宽度在 tile=4096 时产生 4096+2048 偏斜尾块<br>**s**：将输入改为 FP32 cast-once 环形缓存复用，同时将 MAX_DIM_TILE_SIZE 从 4096 调整为 3072（使 dim=6144 均分为 3072+3072） | PR-10507 在 910B2 48 个配置实测：总设备耗时 53,427.6 -> 42,704.5 µs（1.251x），峰值单配置 6,721.4 -> 4,674.3 µs（1.438x），结果 bit-exact（[PR-10507.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/05-community-causal-conv1d-cast-once-a2/docs/PR-10507.md)，2026-12） |
| `KS-MIX-001` | `L1` | 910B, 910C, Atlas-A2, Atlas-A3 · `9.0.0+` | **c**：Gated DeltaNet 等结构存在连续 QKV 搬运与 gating 计算拆分多次 launch 的显著调度与访存开销<br>**s**：采用 MIX_AIC_1_2 异构核，在单次 launch 内由 AIC 并行执行 QKV DMA、AIV 执行 GDN gating 计算 | PR-16895 实测：Eager 提速 2.67x-3.69x（1024 tok 从 364.5 -> 98.8 µs），Graph replay 提速 2.85x-3.22x（1 tok 从 13.12 -> 4.60 µs），Qwen3.6-27B 端到端吞吐 +3.16%、TPOT -3.34%（[PR-16895.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/07-community-gdn-qkv-gating-fusion-a2-a3/docs/PR-16895.md)，2026-12） |
| `KS-SYNC-002` | `L1` | 910B2, Atlas-A2 · `9.0.1` | **c**：融合量化算子（如 INT8 GroupedMatmulSwigluQuantWeightNZ）内部存在过宽的全局 PIPE_ALL 屏障阻塞无关流水<br>**s**：仅做 +7/-6 行最小改动，将 PIPE_ALL 精确收敛为 PIPE_V 配合 V_S/S_V 事件同步，保持字节级等价 | PR-15725 在 910B2 CANN 9.0.1 上对 [16384,2048]x[2048,1536] 做平衡配对 A/B 实测：373.094 -> 364.210 µs（-2.36%，6/6 配对全胜，对照组仅 -0.04%），byte-exact（[PR-15725.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/08-community-gmm-nz-scale-sync-a2/docs/PR-15725.md)，2026-12） |
| `KS-DMA-004` | `L1` | 910B3, Atlas-A2 · `9.0.0` | **c**：矩阵行数较大但列数很小（n < 8），逐行 DataCopy 产生大量碎事务且 MTE2/MTE3 占比极高<br>**s**：将逐行搬运合并为带 stride 的批量突发 DMA，同时保持矩阵行向量化处理 | 14-contest-mhc-sinkhorn-a2 在 910B3 CANN 9.0.0 实测：mte2/mte3 降低 54% / 68%，1024x6 从 40.83 -> 33.49 µs（-18.0%），1024x4 从 36.37 -> 33.60 µs（-7.6%；较标量 3,048.97 µs 向量化后 28.4 µs 约 107x）（[mhc_sinkhorn_optimization.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/14-contest-mhc-sinkhorn-a2/docs/mhc_sinkhorn_optimization.md)，2026-12） |
| `KS-CUBE-002` | `L1` | 910B, Atlas-A2 · `9.2.0.B020` | **c**：mat_mul_v3 在 sc_splitk_al1_fullload 小 M（M=32/64）路径下，B 矩阵污染 L2 且 baseN=512 挤压 baseK 至 32<br>**s**：对复用的 A 矩阵开启 L2 CacheHint、对低复用 B 矩阵关闭 L2，并约束 baseN 防止 baseK 被压缩到 32 | MR-10720 在 910B CANN 9.2.0.B020 实测：ATK 平均加速 +19%，且无回退用例（[MR-10720.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/34-matmul/docs/MR-10720.md)，2026-12） |
| `KS-SPLITK-001` | `L1` | 910C, Atlas-A3 · `9.0.0` | **c**：BatchMatmul 短 M、窄 N、长 K（M<128, 64<=N<=256, K>=2048）导致 Cube 核数利用率不足<br>**s**：启用 Split-K 并将 K_block 设为 1024（避免过小的 512 或过大的 2048） | 12-contest-batchmatmul-maxsum-a3 实测（Atlas-A3, CANN 9.0.0）：OJ case 15 从 33.14 -> 15.75 µs（2.10x）；反例对比 K_block=512 退化（25.7 -> 33.5 µs），K_block=2048 退化（15.75 -> 16.16 µs）（[optimal_log.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/12-contest-batchmatmul-maxsum-a3/docs/optimal_log.md)，2026-12） |
| `KS-QSA-001` | `L1` | 910C, Atlas-A3 · `8.2.RC1` | **c**：长上下文（64K）稀疏/量化注意力的 Decode 与短/长序列混合分发<br>**s**：Decode 使用 48-AIV Split-K（125 KB < 192 KB UB arena，3x GQA 复用，1 次批量 HardEvent::V_S 替代 PIPE_ALL）；S>=128 路由至 Cube FIA | Flash-QSA-Ascend 实测（910C, CANN 8.2.RC1）：B=1 64K Decode 达 0.0396 ms；B=16 从 6.409 -> 1.268 ms（5.05x），B=32 从 12.519 -> 2.334 ms（5.36x）；8-NPU 48L 64K Decode 从 131.54 -> 40.02 ms/tok（3.29x）（[README.md](https://github.com/DAGroup-PKU/ResearchBoost-Agent/blob/ascend/Flash-QSA-Ascend/README.md)，2026-12） |
| `KS-3DGS-001` | `L1` | 910C, Atlas-A3 · `8.2.RC1` | **c**：3DGS 光栅化存在 AiCPU 回退（ArgSort/repeat_interleave）、高 HBM 往返与逐梯度 PIPE_ALL 同步<br>**s**：编写 5 个融合 Ascend C 核，采用 16x16 UB tile，以 1 次 HardEvent::V_S 批量同步 9 个梯度（移除 8/9 PIPE_ALL）并消除 AiCPU 算子 | Faster-3DGS-Ascend 实测（910C, CANN 8.2.RC1）：单步 430.15 -> 13.44 ms/iter（32.01x），HBM 1,299.9 -> 183.6 MB（降 7.08x）；完整 1297x840 达 28.10 ms/iter（203.46x）（[README.md](https://github.com/DAGroup-PKU/ResearchBoost-Agent/blob/ascend/Faster-3DGS-Ascend/README.md)，2026-12） |
| `KS-A5-MTE2-001` | `L1` | Ascend-950, Atlas-A5 · `9.2+` | **c**：Ascend 950（DAV_3510, 1C2V）稀疏 MLA 注意力受限于 MTE2 发射带宽、scale 搬运碎片及 I-Cache（32K/16K/8K）约束<br>**s**：采用 gather2（burst_count=2）与 token data/scale 同址布局，设置 RESCALE_THRES=6 跳过非必要 rescale，用 VLOOP 与融合 main/drain 循环适配 I-Cache | DeepSeek FlashMLA（2026-09-30）实测：Prefill 达 410 TFLOPS（95% 峰值），Decoding 达 360 TFLOPS（83% 峰值）（[20260930-ascend-prefill-deep-dive-zh.md](https://github.com/deepseek-ai/FlashMLA/blob/main/docs/20260930-ascend-prefill-deep-dive-zh.md)，2026-09） |
| `KS-SCALAR-001` | `L2` | 910B, 910C, Atlas-A2, Atlas-A3 · `all` | **c**：msprof 显示 scalar_time 偏高且 TPipe 作为大对象内嵌于 Kernel 类成员中<br>**s**：将 TPipe* 从 Kernel 类成员移至外部或按指针传入，减少类初始化与寻址开销 | Ascend 官方 agent-skills 量化实测：scalar_time -17%（[agent-skills](https://github.com/Ascend/agent-skills)，2026-12） |
| `KS-DMA-001` | `L2` | 910B, 910C, Atlas-A2, Atlas-A3 · `all` | **c**：访存密集型算子仅做到 32B 基础对齐或单次 DataCopy 突发块过小（< 16 KiB）<br>**s**：将关键 GM 读写首址与跨度提升至 512B 对齐，并将单次 DataCopy 块合并到 >= 16 KiB | Ascend 官方 agent-skills 量化实测：512B 对齐相比 32B 最高可提升 +30% HBM 带宽；>= 16 KiB 达到带宽饱和拐点（[agent-skills](https://github.com/Ascend/agent-skills)，2026-12） |
| `KS-CUBE-001` | `L2` | 910B, 910C, Atlas-A2, Atlas-A3 · `all` | **c**：存在 C 矩阵累加写回开销的特定小 M Matmul shape（如 64x256x256）<br>**s**：启用 Matmul 累加写回 enAtomic=1，避免额外初始化或二次读改写 | Ascend 官方 agent-skills 量化实测：64x256x256 下 cycle -12.4%（[agent-skills](https://github.com/Ascend/agent-skills)，2026-12） |

## 已证伪反例与踩坑

| ID | 等级 | SoC / CANN | 证伪对象 / 条件 $c$ 与避坑策略 $s$ | 实测反例证据 $e$ 与来源 |
| --- | :---: | --- | --- | --- |
| `KS-MYTH-001` | `L1` | 910C, Atlas-A3 · `9.0.0` | **反例证伪：“Matmul 直写 UB 省掉 GM 往返必更快”**<br>**c**：企图用 Matmul -> UB 直写代替 GM C scratch 缓冲以省掉往返搬运<br>**s**：禁止盲目采用直写 UB；改用双缓冲 GM C scratch + 异步 IterateAll | 12-contest-batchmatmul-maxsum-a3 实测：64x4096x128 直写 UB 从 82.8 -> 112.9 µs（慢 +36%），未对齐 N-tail 甚至退化至 ms 级；改用双缓冲 GM C scratch + 异步 IterateAll 后提速（47.8 -> 38.1 µs，85.7 -> 66.8 µs）（[optimal_log.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/12-contest-batchmatmul-maxsum-a3/docs/optimal_log.md)，2026-12） |
| `KS-MYTH-002` | `L1` | 910B3, Atlas-A2 · `9.0.0` | **反例证伪：“删掉 PipeBarrier<PIPE_V> 能消除小 Batch Scalar 开销”**<br>**c**：小 Batch 算子观测到 Task - aiv 约 2.8-3.4 µs 时，企图靠狂删 PIPE_V 屏障压低延迟<br>**s**：禁止无收益删除同步屏障引入正确性风险；应将主矛盾转回启动底噪或算子融合 | 14-contest-mhc-sinkhorn-a2 实测（910B3, CANN 9.0.0）：删光每 pass 全部 62 个 PipeBarrier<PIPE_V> 仅省 0.14 µs/pass（2.26 ns/barrier），Scalar 收益为 0；Task - aiv（2.8-3.4 µs）属于硬件/调度启动底噪（[mhc_sinkhorn_optimization.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/14-contest-mhc-sinkhorn-a2/docs/mhc_sinkhorn_optimization.md)，2026-12） |
| `KS-MYTH-003` | `L1` | 910B3, Atlas-A2 · `9.0.0` | **反例证伪：微秒级小 Case 的核内微调突破不了 87%-91% 循环外开销与 5%-8% OJ 噪声**<br>**c**：单算子延迟落入 2-5 µs 极小区间且 OJ 单次评测仅依据总耗时打分<br>**s**：禁止在任务循环内追逐亚微秒波动或把 ±0.32 分误判为优化收益；自定义核也须校验大 token 区间是否反退化 | 13-contest-mhc-expand-a2 实测：c1（2.24 µs）/ c5（2.57 µs）的实际 task-loop 工作量 W 仅 0.55 µs，87%-91%（4.16-4.36 µs）在 task loop 之外；同二进制 OJ 波动达 5%-8%（±0.32 分）；且 PR-17775 自定义 mhc_expand 在 <=1024 token 胜出但在 eager 3500 token 下退化（[mhc_expand_optimization.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/13-contest-mhc-expand-a2/docs/mhc_expand_optimization.md)，2026-12） |
| `KS-MYTH-004` | `L1` | 910B, 910B2, Atlas-A2 · `9.0.0+` | **反例证伪：“Eager 模式提速 = Graph 模式必提速”**<br>**c**：仅在 Eager 模式下测得融合/通信算子显著提速便直接上线 Graph 模式部署<br>**s**：必须对目标运行模式（Eager / Graph）与端到端精度指标（NLL/PPL）分别实测验收 | PR-13426（dispatch_ffn_combine W8A8 MoE，DeepSeek TP8/EP8）实测：Eager 端到端吞吐 +3.77% 到 +15.91%（MoE 算子延迟降 52%-55%），但在 Graph 模式下反而退化 -0.01% 到 -3.71%，且伴随 GSM8K NLL +0.02856 / PPL +2.90%（[PR-13426.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/11-community-w8a8-fused-moe-a2-pr-13426/docs/PR-13426.md)，2026-12） |
| `KS-MYTH-005` | `L1` | 910C, Atlas-A3 · `9.0.0` | **反例证伪：无条件跨核 N-Split 或盲目缩小 tileM 导致严重退化**<br>**c**：在 M 足够大（如 M=512）时无条件启用跨核 N-Split，或把 64<=M<128 / 512x512 的 tileM 强行压到 32/64<br>**s**：分 Shape 桶严格设限并逐桶 A/B 验证，禁止用单一激进 split/tile 覆盖全区间 | 12-contest-batchmatmul-maxsum-a3 实测：M=512,N=2048,K=128 启用 N-Split 从 83.2 -> 190.3 µs（+129%）；64<=M<128 用 tileM=32 使 OJ case 15 从 ~34 -> 76.79 µs；512x512x256 用 tileM=64 从 37.5 -> 49.7 µs（[optimal_log.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/12-contest-batchmatmul-maxsum-a3/docs/optimal_log.md)，2026-12） |
| `KS-A5-1C1V-001` | `L1` | Ascend-950, Atlas-A5 · `9.2+` | **反例证伪：Ascend 950（A5）采用 1C1V 绑定会撞上三重带宽/发射墙**<br>**c**：在 Ascend 950（DAV_3510）上仅用 1 个 AIV 配 1 个 AIC（1C1V）跑高密度稀疏注意力<br>**s**：放弃 1C1V，改用 1C2V 协同并行分担访存与反量化 | DeepSeek FlashMLA（2026-09-30）实测：1C1V 同时撞上 MTE2 issue queue=16、Dequant 算力瓶颈与 FixPipe 128 B/cyc 带宽墙（要求 B_TOPK > 73.14 才能喂饱）（[20260930-ascend-prefill-deep-dive-zh.md](https://github.com/deepseek-ai/FlashMLA/blob/main/docs/20260930-ascend-prefill-deep-dive-zh.md)，2026-09） |
| `KS-A5-BIU-001` | `L1` | Ascend-950, Atlas-A5 · `9.2+` | **反例证伪：Ascend 950 稀疏 GM->L1 期望 BIU 自动合并会撞 L2 带宽墙**<br>**c**：源端或目的端不连续时将稀疏 token 直接 GM -> L1 搬运<br>**s**：仅在 src 与 dst 同时连续时依赖 BIU 合并；稀疏场景改用 gather2（burst_count=2）与同址布局 | DeepSeek FlashMLA（2026-09-30）实测：BIU 仅当 src+dst 双连续时合并请求；稀疏 GM->L1 直接撞上 5 TB/s L2 总带宽墙（[20260930-ascend-prefill-deep-dive-zh.md](https://github.com/deepseek-ai/FlashMLA/blob/main/docs/20260930-ascend-prefill-deep-dive-zh.md)，2026-09） |
| `KS-A5-ACCUM-001` | `L1` | Ascend-950, Atlas-A5 · `9.2+` | **反例证伪：Ascend 950 通过单位阵 Matmul 在 L0C 内做 rescale 往返代价过高**<br>**c**：为避开 FixPipe/UB 搬运而在 L0C 用单位阵乘法实现 online softmax rescale<br>**s**：禁止无谓的单位阵 Matmul rescale；使用阈值跳过（RESCALE_THRES=6）降低 rescale 触发频次 | DeepSeek FlashMLA（2026-09-30）实测：单位阵 Matmul 做 L0C rescale 往返固定耗费 8,192 cycles（无 HF32 时按 256 FMA/cyc 计算）（[20260930-ascend-prefill-deep-dive-zh.md](https://github.com/deepseek-ai/FlashMLA/blob/main/docs/20260930-ascend-prefill-deep-dive-zh.md)，2026-09） |
| `KS-PROF-001` | `L2` | generic · `all` | **反例警示：msprof 同 OP Type 混淆与 WAIT_ANCHOR_FALSE_HOTSPOT 假热点**<br>**c**：多同名 OP Type 并存或短算子（< 100 µs）出现 wait_ratio > 0.95<br>**s**：结合 Task 级时间线与输入 shape/序号交叉定位，勿将 < 100 µs 且 wait_ratio > 0.95 的等待锚点直接判定为真实计算瓶颈 | Ascend 官方 agent-skills 实测规则：存在同名 OP Type 匹配冲突及 WAIT_ANCHOR_FALSE_HOTSPOT（< 100 µs & wait_ratio > 0.95）假热点误判（[agent-skills](https://github.com/Ascend/agent-skills)，2026-12） |

## 真机多步消融轨迹

### `TRACE-FIELD-ICACHE-001` — 现场实测：模板槽位收敛 + .o 压入 32 KiB L1 I-Cache 与 CANN 9.1.0 noinline 踩坑轨迹
- **环境**：910B, Atlas-A2 · CANN `9.1.0` · 核验：`2026-12` · 来源：`field-tuning:v36-v38`
- **基线**：7-slot 模板展开导致 .o 超出 32 KiB L1 I-Cache，调度与取指开销偏高
- **最终结果**：v36 将 .o 压缩至 22.2 KiB / 26.3 KiB (< 32 KiB)，效果立竿见影；确认 v37/v38 冷路径 noinline 为绝对红线
  - Step 1（保留）：模板槽位从 7-slot 收敛至 4-slot / 2-slot，减少二进制膨胀与分发开销
  - Step 2（保留）：v36 将关键 kernel .o 体积压至 22.2 KiB / 26.3 KiB（< 32 KiB L1 I-Cache），立刻获得实测提速
  - Step 3（回滚/红线）：v37/v38 尝试对设备端冷路径加 __attribute__((noinline))，在 CANN 9.1.0 触发编译器 Bug 导致线上 WA 0 分；已沉淀为 RL-COMP-001

### `TRACE-A5-FLASHMLA-001` — DeepSeek FlashMLA：Ascend 950（A5）DSA Prefill 95% / Decoding 83% 演进轨迹
- **环境**：Ascend-950, Atlas-A5 · CANN `9.2+` · 核验：`2026-09` · 来源：[20260930-ascend-prefill-deep-dive-zh.md](https://github.com/deepseek-ai/FlashMLA/blob/main/docs/20260930-ascend-prefill-deep-dive-zh.md)
- **基线**：1C1V 绑定撞上 MTE2 Q=16、Dequant 与 FixPipe 128 B/cyc 三重墙；稀疏 GM->L1 撞 5 TB/s L2 带宽墙；L0C 单位阵 rescale 耗 8,192 cycles
- **最终结果**：Prefill 达到 410 TFLOPS（95% 峰值利用率），Decoding 达到 360 TFLOPS（83% 峰值利用率）
  - Step 1（否定）：弃用 1C1V（FixPipe 128 B/cyc 需 B_TOPK > 73.14），转向 1C2V 协同架构
  - Step 2（保留）：以 gather2（burst_count=2）+ token data/scale 同址布局替换稀疏 GM->L1 直搬
  - Step 3（否定）：弃用单位阵 Matmul L0C rescale（8,192 cycles），改用 RESCALE_THRES=6 跳过非必要 rescale
  - Step 4（保留）：引入 VLOOP 与融合 main/drain 循环适配 Cube 32K / Vector 16K / SIMD-VF 8K I-Cache，达成 410 / 360 TFLOPS

### `TRACE-A3-BMMS-001` — BatchMatmul+MaxSum（Atlas-A3）多日分桶消融与反例回滚轨迹
- **环境**：910C, Atlas-A3 · CANN `9.0.0` · 核验：`2026-12` · 来源：[optimal_log.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/12-contest-batchmatmul-maxsum-a3/docs/optimal_log.md)
- **基线**：(1,64,64,32) 初始 1,958.7 µs；(64,32,64,64) 误入 Scalar 兜底 WA 且 11,684.7 µs；OJ case 15 为 33.14 µs
- **最终结果**：(1,64,64,32) 降至 14.2 µs；(64,32,64,64) 切 Cube 后通过且降至 29.6 µs（395x）；OJ case 15 降至 15.75 µs（2.10x）
  - Step 1（保留/红线）：限制 Scalar 路径仅 B*M*N*K<=8192，修复 (64,32,64,64) WA（11,684.7 -> 29.6 µs），(1,64,64,32) 优化至 14.2 µs
  - Step 2（回滚）：尝试 Matmul 直写 UB 省 GM 往返，64x4096x128 退化 82.8 -> 112.9 µs（+36%），未对齐 N-tail 至 ms 级
  - Step 3（保留）：改用双缓冲 GM C scratch + 异步 IterateAll，实测 47.8 -> 38.1 µs 及 85.7 -> 66.8 µs
  - Step 4（分桶保留/回滚）：N-Split 在小 M 下 82.8 -> 23.8 µs，但在 M=512,N=2048,K=128 退化 83.2 -> 190.3 µs（+129%）已回滚
  - Step 5（甜点锁定）：短 M 长 K 启用 Split-K，K_block=1024 使 OJ case 15 从 33.14 -> 15.75 µs（2.10x）；K_block=512（25.7 -> 33.5 µs）与 2048（15.75 -> 16.16 µs）均退化放弃

### `TRACE-910B3-SINKHORN-001` — mhc_sinkhorn（910B3）标量 3,048.97 µs -> 向量 28.16 µs 与跨步 DMA/屏障证伪轨迹
- **环境**：910B3, Atlas-A2 · CANN `9.0.0` · 核验：`2026-12` · 来源：[mhc_sinkhorn_optimization.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/14-contest-mhc-sinkhorn-a2/docs/mhc_sinkhorn_optimization.md)
- **基线**：初始标量实现耗时 3,048.97 µs
- **最终结果**：主路径逐步降至 28.16 µs（约 108x）；n<8 跨步 DMA 将 1024x6 从 40.83 -> 33.49 µs（-18.0%），mte2/mte3 降 54%/68%
  - Step 1（保留）：标量 3,048.97 µs -> step-4 116.96 µs -> step-5 37.41 µs -> step-6a 31.05 µs -> step-6b 28.16 µs
  - Step 2（保留）：step-7 对 n<8 用跨步突发 DMA 替代逐行搬运，mte2/mte3 -54%/-68%，1024x6 40.83 -> 33.49 µs（-18.0%），1024x4 36.37 -> 33.60 µs（-7.6%）
  - Step 3（证伪）：删光每 pass 全部 62 个 PipeBarrier<PIPE_V> 仅省 0.14 µs/pass（2.26 ns/barrier），Scalar 收益为 0；确认 Task - aiv（2.8-3.4 µs）为启动底噪

### `TRACE-910C-FLASHQSA-001` — Flash-QSA（910C）消除 64K Prefill TIMEOUT 并实现 8-NPU Decode 3.29x 加速轨迹
- **环境**：910C, Atlas-A3 · CANN `8.2.RC1` · 核验：`2026-12` · 来源：[README.md](https://github.com/DAGroup-PKU/ResearchBoost-Agent/blob/ascend/Flash-QSA-Ascend/README.md)
- **基线**：64K Prefill 稠密布尔 mask 分配 >40 GiB 触发 AICORE_TIMEOUT (507014)；8-NPU 48L 64K Decode 为 131.54 ms/tok
- **最终结果**：B=1 64K Decode 达 0.0396 ms；B=32 加速 5.36x；8-NPU 48L 64K Decode 降至 40.02 ms/tok（3.29x），Prefill 加速 1.52x
  - Step 1（修复红线）：以 S_sub=1024 分块与 UB 内 expand_bool_mask 替代稠密 mask（>40 GiB -> <=64 MB），消除 507014 超时
  - Step 2（保留）：实现 48-AIV Split-K FlashDecoding（125 KB < 192 KB UB arena + 3x GQA 复用 + 1 次批量 HardEvent::V_S 替代 PIPE_ALL）
  - Step 3（保留）：S>=128 自动分流至 Cube FIA，实现 B=16 6.409 -> 1.268 ms（5.05x）、B=32 12.519 -> 2.334 ms（5.36x）及 8-NPU Decode 3.29x / Prefill 1.52x

## 硬件实测基线与天花板

| SKU | SoC | AIC / AIV | UB (物理/安全) | L1 I-Cache | HBM BW / Cube FP16 | 空核底噪 ref | 来源 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `ascend910b1_b2` | 910B, 910B1, 910B2, Atlas-A2 | 24 / 48 | 192 / 172 KB | 32 (v36 verified: 22.2K/26.3K fits) | 1600 / 313-320 | TBD (measure on target) | [CANN-AscendC-optimization-Cases](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases) (2026-12) |
| `ascend910b3` | 910B, 910B3, Atlas-A2 | 20 / 40 | 192 / 172 KB | 32 (typical L1 I-Cache budget) | 1400 / 280 | 2.8-3.4 us (Task-AIV floor on Sinkhorn; 2.24 us minimal c1) | [mhc_sinkhorn_optimization.md](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases/blob/main/14-contest-mhc-sinkhorn-a2/docs/mhc_sinkhorn_optimization.md) (2026-12) |
| `ascend910b4` | 910B, 910B4, Atlas-A2 | 20 / 40 | 192 / 172 KB | 32 (typical L1 I-Cache budget) | 1200 / 256 | 3.5 | `field-probe:AtomGit-910B4 (npu-smi 25.5.1, CANN 9.2.1)` (2026-12) |
| `ascend910c_die` | 910C, Atlas-A3 | 24 (per die observed in Flash-QSA/3DGS) / 48 (per die observed in Flash-QSA/3DGS) | 192 (125 KB arena verified) / 172 KB | 32 (typical L1 I-Cache budget) | 1600 (per die ref) / 376 (per die ref) | TBD (measure on target) | [README.md](https://github.com/DAGroup-PKU/ResearchBoost-Agent/blob/ascend/Flash-QSA-Ascend/README.md) (2026-12) |
| `ascend950` | Ascend-950, Atlas-A5 | 32 (1.65 GHz ref) / 64 (2 per AIC) | TBD (query PlatformAscendC) / TBD (query PlatformAscendC) KB | Cube=32, Vector=16, SIMD-VF=8 | TBD (L2=5 TB/s, FixPipe=128 B/cyc/core 1C1V) / 4096 FMA/cyc/AICore (BF16/FP16); Prefill 410 TFLOPS (95%) / Decode 360 TFLOPS (83%) | TBD (measure on target) | [20260930-ascend-prefill-deep-dive-zh.md](https://github.com/deepseek-ai/FlashMLA/blob/main/docs/20260930-ascend-prefill-deep-dive-zh.md) (2026-09) |

## 调优元纪律（Meta-Skills）

完整 7 条实测调优元纪律见 [knowledge/meta_skills.md](knowledge/meta_skills.md)（`MS-01` ~ `MS-07`：开工红线门禁、`.o < 32 KiB` 与本地门禁前置、2 轮无增益架构跃迁、每 3 版减法消融、配对 A/B 与 OJ 噪声认知、Eager/Graph 双验收、正反例回写闭环）。

---

> 本文件由 `python scripts/build_readme.py` 自动生成，请勿手工直接修改。更新数据后运行 `python scripts/build_readme.py && python scripts/check_freshness.py --offline --json`。
