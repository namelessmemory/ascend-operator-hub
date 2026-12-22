# Ascend Operator Hub（V4：昇腾 AI 算子调优参考知识库）

> **纯参考知识库 + 离线微架构与模式手册 + 硬件代际硬隔离**：本仓专为 AI Agent 与算子工程师**查阅参考**而构建，不预设全流程自动调优闭环或防作弊治理指令，也不存放大体积 PDF / PPT 二进制文件。

当前共收录 **34** 条已核验外部链接（**Tier S 核心首选：23** ｜ **Tier A 重要参考：11**），**17** 条实战实证 **Kernel Skill 三元组 `σ=(c,s,e)`**（`VERIFIED`=11 ｜ `ANTI_PATTERN`=6），**12** 条**已证实绝对红线**（零性能建议混入），并配套 **7** 篇本地离线技术参考与 Meta-Skill 文档。新增/剔除准则与硬件隔离规范见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 本地离线参考知识与检索入口

- **Agent 检索引导**：[`AGENTS.md`](AGENTS.md)（参考库定位、检索命令与硬件标签说明）
- **离线微架构与算子模式手册（`knowledge/`）**：
  - [`knowledge/hardware_specs.md`](knowledge/hardware_specs.md) — AIC/AIV 1:2 分离架构、910B 片上存储预算（192 KiB UB）、Ascend 950 / A5 架构差异与代际硬隔离矩阵
  - [`knowledge/msopprof_diagnosis.md`](knowledge/msopprof_diagnosis.md) — `msprobe` / `mssanitizer` / `msprof op` / `msprof-analyze` 工具速查、流水线单元、症状诊断矩阵与 Roofline 指标
  - [`knowledge/ascendc_pitfalls.md`](knowledge/ascendc_pitfalls.md) — 32B/512B 对齐、双缓冲 UB 减半、ND/NZ 布局、`TQue`/同步死锁、FP32 累加与 CUDA→昇腾移植陷阱
  - [`knowledge/gemm_and_layout.md`](knowledge/gemm_and_layout.md) — Cube 流水线分块、`FRACTAL_NZ` 布局、FixPipe 融合、L2 Swizzle 与 Grouped/MoE GEMM 模式
  - [`knowledge/attention_mla_fusion.md`](knowledge/attention_mla_fusion.md) — AIC/AIV 非对称流水、Online Softmax 与 skip-scale、1C2V vs 1C1V 权衡、MLA/DSA 稀疏访存与融合
  - [`knowledge/moe_comm_and_quant.md`](knowledge/moe_comm_and_quant.md) — MoE EP 通算重叠（A2/A3 `MC2` vs A5 `HCOMM`/`UBMEM`/`URMA`）与低比特量化（`W4A16`/`FP8`/`HiF8`/`MXFP4`）
  - [`knowledge/meta_skills.md`](knowledge/meta_skills.md) — 实战调优元规则（Meta-Skills MS-01~MS-07）：.o < 32 KiB 门禁、连续 2 轮无增益切架构、每 3 版减法消融与版本绑定禁忌晋升
- **确定性检索 CLI（零第三方依赖）**：
  - 查外部索引：`python scripts/query_hub.py --soc Atlas-A2 --topic mla --include-ref`
  - 查本地离线手册：`python scripts/query_hub.py --scope knowledge --keyword "skip-scale"`
  - 联合检索（JSON）：`python scripts/query_hub.py --scope all --soc Atlas-A5 --keyword "DeepEP" --json`
  - **改码前必查绝对红线**：`python scripts/query_hub.py --redlines --soc Atlas-A2 --cann 9.1.0 --json`
  - 查性能反模式实例：`python scripts/query_hub.py --skills --kind anti_pattern --json`
  - 查实战正向实证：`python scripts/query_hub.py --skills --keyword "32 KiB" --json`
  - 查 L1 硬实证 / 硬件基线 / 演进轨迹：`python scripts/query_hub.py --skills --grade L1 --json` ｜ `--hardware --soc 910B4` ｜ `--traces --soc Atlas-A5`
  - 防过时与完整性门禁：`python scripts/check_freshness.py --offline`（线上加 `--json` 同步检测 HTTP 与 GitHub 活跃度）

## 收录原则与硬件隔离标签规范

- **只留高权威算子知识**：聚焦 Attention / MLA / DSA / NSA、GEMM / Grouped GEMM、MoE 通算重叠（`MC2` / `DeepEP-Ascend`）、FP8 / HiF8 / FP4 / W4A16 低比特量化、CANN 开源底座与 DSL（`catlass` / `ops-*` / `hcomm` / `pto-isa` / `pypto` / `AscendNPU-IR` / `triton-ascend` / `tilelang-ascend` / `DeepGEMM-Ascend` / `FlashMLA` / `vllm-ascend` / `sgl-kernel-npu`），以及 `msprof` / `msopprof` / `msSanitizer` / `msProbe` 工具链。
- **严格剥离流程噪音**：不收录全流程 Agent 工作流 Skill、LLM-for-Kernel / RL 自动写核论文、评测基准元论文、个人二手打包案例仓与已被替代的早期基线（如 FA3）。
- **硬件代际与跨平台硬隔离标签（`soc`）**：
  - 昇腾硬件：`910B` / `Atlas-A2`、`910C` / `Atlas-A3`、`Ascend-950` / `Atlas-A5`（`DeepGEMM-Ascend`、`DeepEP-Ascend`、`FlashMLA` main 分支仅面向 `Ascend-950` / CANN 9.2+–9.3+，不可直接套用至 `910B` / `Atlas-A2` / `Atlas-A3`）
  - 非昇腾算法参照：`nvidia-gpu` + `methodology-ref`（仅作算法/架构参照，不可直接编译于昇腾）
  - 通用标签：`cross-platform`（跨硬件理论/标准）、`generic`（与具体 SoC 无关的通用工具）
- **人机共读 + 防失效**：`data/*.yaml` 为外部索引唯一数据源（`README.md` 由 `scripts/build_readme.py` 自动生成并校验重复 URL），易失效外链请补充 `archive_url` 快照。

## 目录导航

1. **已证实绝对红线库（Verified Absolute Redlines）**（`12` 条：`hw_isa_law`=`11` / `version_bug`=`1`）— 数据源：[`data/verified_redlines.yaml`](data/verified_redlines.yaml)
2. **实战实证经验库：Kernel Skill 三元组 σ = (c, s, e)**（`17` 条：`VERIFIED`=`11` / `ANTI_PATTERN`=`6`）— 数据源：[`data/empirical_skills.yaml`](data/empirical_skills.yaml)
3. **官方技术文档、Profiling 与排障工具链**（`6` 条：S=`5` / A=`1`）— 数据源：[`data/docs_and_tools.yaml`](data/docs_and_tools.yaml)
4. **生产级核心算子库、模板引擎与多前端 DSL**（`21` 条：S=`14` / A=`7`）— 数据源：[`data/core_ops_and_dsl.yaml`](data/core_ops_and_dsl.yaml)
5. **核心 AI 算子与硬件架构论文**（`5` 条：S=`3` / A=`2`）— 数据源：[`data/papers.yaml`](data/papers.yaml)
6. **深度技术报告与架构解析博客**（`2` 条：S=`1` / A=`1`）— 数据源：[`data/deep_dives.yaml`](data/deep_dives.yaml)

---

## 已证实绝对红线库（Verified Absolute Redlines）

> 仅收录踩中即必触发 WA / 死锁 Hang / 越界 OOM / 编译失败 / 硬件不兼容的已证实绝对硬红线；不含任何性能建议或权衡项（性能反模式已隔离至 data/empirical_skills.yaml）。（数据源：[`data/verified_redlines.yaml`](data/verified_redlines.yaml)）

| ID | 类别 / 性质 | 硬件 / CANN | 禁止动作 | 安全替代方案 | 证据与检测 |
| :--- | :---: | :--- | :--- | :--- | :--- |
| `RL-COMP-001` | `compiler_bug_wa`<br>`version_bug` | `910B`, `Atlas-A2`<br>CANN `9.1.0` · `2026-12` | **CANN 9.1.0 设备端冷路径严禁加 __attribute__((noinline))**：严禁在设备端冷路径函数上添加 __attribute__((noinline)) | 通过精简模板槽位（7-slot -> 4/2-slot）、合并重复分支或拆分 TilingKey 控制 .o 体积（<= 32 KiB） | v37/v38 实测添加后触发 CANN 9.1.0 编译器 Bug 导致线上判题 WA 0 分；移除后立即恢复正常<br>检测：`grep -rn 'noinline' op_kernel/` |
| `RL-ISA-001` | `isa_incompatible`<br>`hw_isa_law` | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | **arch22（910B/A2/A3）严禁混用 arch35（Ascend 950/A5）专属原语与库**：严禁引入 arch35（DAV_3510 / Ascend 950 / A5）专属指令或接口（RegBase、MicroAPI、VF、RVEC、aclnnGemmSyrk、DeepGEMM-Ascend） | 使用适配 A2/A3 的 Ascend C 标准 API、cann/catlass、ops-transformer 或 triton-ascend | 硬件微架构与指令集代际硬隔离；跨代混用必触发编译报错或非法指令运行异常<br>检测：`grep -rnE 'RegBase\|MicroAPI\|RVEC\|aclnnGemmSyrk' op_kernel/ op_host/` |
| `RL-SYNC-001` | `deadlock_hang`<br>`hw_isa_law` | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | **严禁 SetFlag / WaitFlag（含 CrossCore*）在条件或尾块分支不成对**：严禁任意执行路径（含 tail、early-return、空块核）跳过配对的 SetFlag 或 WaitFlag，或颠倒事件顺序 | 保证每条控制流分支上 Signal/Wait 数量与顺序严格一一对应，修改同步逻辑后必跑 synccheck | 信号缺失或顺序倒挂必导致 NPU 硬件永久挂起（Hang 死锁/超时）<br>检测：`mssanitizer --tool=synccheck <your_operator_exec>` |
| `RL-SYNC-002` | `deadlock_hang`<br>`hw_isa_law` | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | **严禁破坏 TQue 生命周期配对、叠手写同步或 DeQue 前读 Tensor**：严禁遗漏成对的 AllocTensor/EnQue/DeQue/FreeTensor，严禁在 TQue 托管缓冲上盲目叠加手写 SetFlag/WaitFlag，严禁在 DeQue 完成前读取 LocalTensor | 严格按 AllocTensor -> 写入 -> EnQue -> DeQue -> 读取 -> FreeTensor 闭环执行；如确需手写事件同步则改用 TBuf | TQue 内部已自动插入跨阶段同步；破坏配对必引发死锁/缓冲泄漏，DeQue 前读取必触发竞态脏数据 WA<br>检测：`mssanitizer --tool=racecheck <your_operator_exec> && mssanitizer --tool=synccheck <your_operator_exec>` |
| `RL-MEM-001` | `illegal_access_oom`<br>`hw_isa_law` | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | **普通 DataCopy 地址/长度/stride 与 LocalTensor 偏移严禁非 32B 对齐**：严禁将非 32 字节对齐的 GM/UB 地址、长度或 stride 传给普通 DataCopy | 非 32B 对齐尾块或变长维度必须改用 DataCopyPad（配 DataCopyExtParams + DataCopyPadExtParams），临时缓冲按 32B 向上取整 | 达芬奇 DMA 硬件最小事务粒度为 32B；非对齐普通搬运必导致静默截断、脏数据 WA 或运行时访存报错<br>检测：`mssanitizer --tool=memcheck <your_operator_exec>` |
| `RL-MEM-002` | `illegal_access_oom`<br>`hw_isa_law` | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | **常驻 UB 总申请字节严禁超过目标芯片物理 UB（910B 为 192 KiB）**：严禁同时常驻 UB 的所有 Buffer 总字节（含 BUFFER_NUM 倍数与 32B 对齐填充）超过物理 UB（192 KiB，安全上限 ~172 KiB） | Host 侧通过 PlatformAscendC::GetCoreMemSize(CoreMemType::UB, ubSize) 动态查询，按扣除双缓冲与临时 TBuf 后的预算切分 Tile | 超限申请必触发编译期分配失败、运行期 OOM 报错或 Triton-Ascend 严重溢出故障<br>检测：`mssanitizer --tool=memcheck <your_operator_exec>` |
| `RL-MEM-003` | `illegal_access_oom`<br>`hw_isa_law` | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | **严禁混淆元素偏移、DataCopyParams（32B Block）与 DataCopyExtParams（Byte）单位**：严禁在 xGm[offset] 中额外乘 sizeof(T)，严禁把 Byte 数传给 DataCopyParams，或把 32B Block 数传给 DataCopyExtParams | 固定核对四套单位：xGm[offset]=元素数、Vector 长度=元素数、DataCopyParams=32B Block 数、DataCopyExtParams=Byte | 单位混用必触发 GM/UB 越界访存或周期性/条纹状精度 WA<br>检测：`mssanitizer --tool=memcheck <your_operator_exec>` |
| `RL-MEM-004` | `illegal_access_oom`<br>`hw_isa_law` | `generic`<br>CANN `8.0+ / 9.0+` · `2026-12` | **大 Shape 下 Host Tiling 与地址偏移严禁使用 int32_t 溢出**：严禁使用 int32_t / uint32_t 直接做大 Shape 元素总数或字节偏移连乘 | 统一使用 int64_t / uint64_t 承担 Host Tiling 与 Device 地址步长计算 | 32 位整型溢出为负数或回绕后必导致非法 GM 地址访问（AICORE Error）或静默越界踩踏<br>检测：`mssanitizer --tool=memcheck <your_operator_exec>` |
| `RL-MEM-005` | `illegal_access_oom`<br>`hw_isa_law` | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | **严禁尾 Tile 错用基准 tileLength 或 GM 基址偏移错用 curTileLength**：严禁在尾 Tile 搬运/计算中仍传基准 tileLength，也严禁在 GM 起始地址偏移中使用 curTileLength | GM 基址固定用 progress * tileLength；实际搬运、计算与写出长度固定用 curTileLength，并覆盖 M=1,7,17,129 等奇数尾块回归测试 | 错用必导致尾部越界读写、末尾元素丢失或相邻核结果互相覆写<br>检测：`mssanitizer --tool=memcheck <your_operator_exec>` |
| `RL-DEBUG-001` | `precision_wa`<br>`hw_isa_law` | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | **严禁 printf 直接打印 half 乱码或残留调试桩/PIPE_ALL 测最终性能**：严禁 AscendC::printf 直接传 half/bfloat16_t（必乱码）；严禁残留 printf、DumpTensor、临时 PipeBarrier<PIPE_ALL>()、blockDim=1 或 -g -O0 -sanitizer 进入性能对比或生产构建 | 打印半精度强制 static_cast<float>(t.GetValue(0)) 并限定核 0；回归性能前彻底清理调试桩并切回 Release 构建 | printf 未强转必输出乱码；遗留 PIPE_ALL/-O0 -sanitizer 会强行串行化并插桩拖慢数倍，产生严重失真基准数据<br>检测：`grep -rnE 'printf\|DumpTensor\|PIPE_ALL\|-sanitizer' op_kernel/ CMakeLists.txt` |
| `RL-PREC-001` | `precision_wa`<br>`hw_isa_law` | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | **ReduceSum / ReduceMax 复用源 LocalTensor 前严禁不备份**：严禁假设归约指令会保持源 LocalTensor 内容不被修改 | 归约前先用 Adds(backup, src, 0.0f, len) 备份，或将归约安排在源张量最后一次读取之后 | 部分归约指令在执行期直接原地改写源缓冲，后续读取必触发系统性精度 WA<br>检测：`msprobe / FP32 golden tolerance check` |
| `RL-PREC-002` | `precision_wa`<br>`hw_isa_law` | `910B`, `Atlas-A2`, `Atlas-A3`, `Ascend-950`, `Atlas-A5`<br>CANN `8.0+ / 9.0+` · `2026-12` | **FP16 / BF16 长归约与 Normalization 严禁不升 FP32 累加**：严禁直接在 FP16 / BF16 中完成长归约、exp 分母累加或运行最大值 rescale 累加 | 先 Cast 升精度至 FP32 完成归约/归一化/累加，写出前再 Cast 回目标精度 | FP16 有效尾数与动态范围极窄，长归约/指数运算必引发精度漂移、NaN 或 Inf 溢出（精度排查第一高频原因）<br>检测：`msprobe / FP32 golden tolerance check` |


---

## 机器可读硬件基线与天花板表（Roofline / I-Cache 真源）

> 按芯片 SKU 提供核数、片上 SRAM、L1 I-Cache、HBM 带宽、峰值算力与空核启动底噪参考值，用于计算效率比 η 与小 Shape 启动底噪（真机请以 PlatformAscendC 与实测微基准覆盖）。（数据源：[`data/hardware_baselines.yaml`](data/hardware_baselines.yaml)）

| SKU | AIC / AIV | UB(物理/安全) / L1 | L1 I-Cache | HBM 参考 BW | Cube / Vec 峰值 | 空核底噪 | 复核 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `ascend910b1_b2` | 24 / 48 | 192/172 KiB / 512 KiB | 32 (typical L1 I-Cache budget) | 1600 | 313-320 / 22 | TBD (measure on target) | `2026-12` |
| `ascend910b3` | 20 / 40 | 192/172 KiB / 512 KiB | 32 (typical L1 I-Cache budget) | 1400 | 280 / 18 (FP32 ref) | 2.0 | `2026-12` |
| `ascend910b4` | 20 / 40 | 192/172 KiB / 512 KiB | 32 (typical L1 I-Cache budget) | 1200 | 256 / 18 (FP32 ref) | 3.5 | `2026-12` |
| `ascend910c_die` | TBD per SKU (query PlatformAscendC) / TBD per SKU (2x AIC) | 192/172 KiB / 512 KiB | 32 (typical L1 I-Cache budget) | 1600 (per die ref) | 376 (per die ref) / 24 (per die ref) | TBD (measure on target) | `2026-12` |
| `ascend950` | 32 (1.65 GHz ref) / 64 (2 per AIC) | TBD (query PlatformAscendC)/TBD (query PlatformAscendC) KiB / TBD (query PlatformAscendC) KiB | Cube=32, Vector=16, SIMD-VF=8 | TBD (L2=5 TB/s, FixPipe=128 B/cyc/core 1C1V) | 4096 FMA/cyc/AICore (BF16/FP16) / MTE2 issue queue=16/AIV | TBD (measure on target) | `2026-09` |

---

## 实战调优轨迹库（多版本消融与正反例账本）

> 记录真实算子从基线到逼近物理极限的逐步演进（单变量改动、.o/流水指标/算力变化与 KEEP/REVERT/TABOO 裁决），零编造数据。（数据源：[`data/tuning_traces.yaml`](data/tuning_traces.yaml)）

### `TRACE-FIELD-ICACHE-001` — 910B 实机模板槽位精简、L1 I-Cache 压制与 CANN 9.1.0 noinline 翻车轨迹
- **环境与算子**：`910B`, `Atlas-A2` ｜ CANN `9.1.0` ｜ `Ascend C multi-variant kernel (field tuning)` ｜ 复核 `2026-12`
- **最终结果**：.o 压入 22.2 KiB / 26.3 KiB（< 32 KiB L1 I-Cache）提速立竿见影；定位并拉黑 CANN 9.1.0 __attribute__((noinline)) WA 0 分 Bug
- **演进步骤**：
  - Step 1 [KEEP] 模板槽位 7-slot -> 4-slot / 2-slot：降低二进制膨胀与调度分派开销
  - Step 2 [KEEP] v36 精简冗余分支与内联，将设备端 .o 压到 22.2 KiB / 26.3 KiB（< 32 KiB L1 I-Cache），实测效果立竿见影
  - Step 3 [TABOO] v37/v38 试图对设备端冷路径加 __attribute__((noinline)) 进一步压体积 -> 触发 CANN 9.1.0 编译器 Bug，线上 WA 0 分，已移除并写入 KS-COMP-001
- **核心经验**：控制设备端代码体积必须靠减法与缩模板槽位，严禁在 CANN 9.1.0 对冷路径加 __attribute__((noinline))。（来源：`field-tuning`）

### `TRACE-A5-FLASHMLA-001` — DeepSeek FlashMLA 昇腾 950 稀疏注意力前向/解码演进轨迹
- **环境与算子**：`Ascend-950`, `Atlas-A5` ｜ CANN `9.2+` ｜ `DeepSeek Sparse Attention (DSA) Prefill & Decoding (h_q=64, d=512)` ｜ 复核 `2026-09`
- **最终结果**：Prefill 达 410 TFLOPS（理论上限 95%），Decoding 达 360 TFLOPS（理论上限 83%）
- **演进步骤**：
  - Step 1 [KEEP] 算存比建模选 h_q=64（vs h_q=128 会占满 256 KB L0C 且 MMAD M=64 已打满 Cube）
  - Step 2 [TABOO] 排除 L0C 原地 rescale 方案（搬出再乘单位阵需 64x64x512 FP32 MMAD，关 HF32 时耗时 8192 周期）-> 改将 FP32 accumulator 放 Vector Core
  - Step 3 [TABOO] 排除 1C1V 方案（MTE2 issue queue=16 仅够 32 token、Dequant 受限、FixPipe 要求 B_TOPK > 73.14）-> 采用 1C2V
  - Step 4 [TABOO] 排除稀疏 KV 直接 GM->L1（BIU 仅源目的均连续才合并，卡在 L2 带宽）-> 改走 GM->UB->SIMD VF ND2NZ->L1
  - Step 5 [KEEP] 启用 skip-scale（RESCALE_THRES=6）、gather2（burst_count=2）、KV data/scale 同 token 相邻排布，以及 VLOOP + 融合 main/drain 循环控制 Cube 32K / Vector 16K / VF 8K icache
- **核心经验**：硬件微架构硬约束（MTE2 队列深度、BIU 合并条件、8K/16K/32K I-Cache）必须在写流水前定量建模排除死路。（来源：`https://github.com/deepseek-ai/FlashMLA/blob/main/docs/20260930-ascend-prefill-deep-dive-zh.md`）


---

## 实战实证经验库：Kernel Skill 三元组 σ = (c, s, e)

> 纯性能实证实例库（与 data/verified_redlines.yaml 绝对红线彻底物理隔离）：记录 verified 正向提速案例与 anti_pattern 性能反模式（特定工况变慢/测不准，非必炸红线），均含证据等级与复核日期。（数据源：[`data/empirical_skills.yaml`](data/empirical_skills.yaml) ｜ 元规则：[`knowledge/meta_skills.md`](knowledge/meta_skills.md)）

### 性能反模式实例（`ANTI_PATTERN` — 特定工况变慢/测不准，非绝对红线）

| ID | 证据 / 权重 | 硬件 / CANN / 复核 | 适用条件 `c` | 策略/禁忌 `s` | 实测正反例证据 `e` |
| :--- | :---: | :--- | :--- | :--- | :--- |
| `KS-A5-1C1V-001` | `L1` / **S** | `Ascend-950`, `Atlas-A5`<br>CANN `9.2+` · `2026-09` | Ascend 950（Atlas A5），DSA/FlashMLA 类稀疏注意力或 FP8/FP4 KV Cache 解码（h_q=64, d=512），试图只配 1 个 AIV（1C1V）留出另一个 AIV 跑通信 | **Ascend 950 稀疏 Attention / 量化解码严禁强用 1C1V 省核**：使用 1C2V（每 AIC 配对 2 个 AIV）分摊 MTE2 发射、反量化、FixPipe 搬出与 Softmax 开销 | 反例（三重瓶颈）：① 单个 AIV 最多 16 个在途 MTE2 请求（gather2 下仅能搬 32 token）；② Decoding 反量化跟不上 Cube 吞吐；③ 1C1V 下 FixPipe 128 B/cyc/core 要求 B_TOPK > 73.14（实际需 96~128 撑爆 UB）；切回 1C2V 后 Prefill 达 410 TFLOPS (95%)、Decoding 达 360 TFLOPS (83%) |
| `KS-A5-ACCUM-001` | `L1` / **S** | `Ascend-950`, `Atlas-A5`<br>CANN `9.2+` · `2026-09` | Online Softmax 触发 rescale-O 时，L0C 不支持原地乘标量，试图将 accumulator 拉回 UB 缩放后再通过乘单位阵放回 L0C | **Ascend 950 FlashAttention 严禁把 Rescale Accumulator 常驻 L0C 并回乘单位阵**：将 FP32 out_accum 维护在 Vector Core（UB）上，仅在未触发 skip-scale（RESCALE_THRES=6）时将 L0C 部分和搬出并累加至 Vector Core | 反例：把 64×512 矩阵从 UB 放回 L0C 至少需做 64×64×512 FP32 MMAD；为保精度关闭 HF32 时 Cube 仅 256 FMA/cyc/core，单次耗时高达 8192 周期，性能不可接受 |
| `KS-A5-BIU-001` | `L1` / **S** | `Ascend-950`, `Atlas-A5`<br>CANN `9.2+` · `2026-09` | Ascend 950 上按 indices 稀疏读取 `[s_kv, d_qk]` ND 格式 KV token 到 L1 做 NZ Cube 计算，试图用带 stride 的 GM->L1 直接完成 ND2NZ | **Ascend 950 稀疏 KV 严禁直接从 GM 搬向 L1 并期望随路合并**：改为先将 KV token 经 MTE2 从 GM 拷贝至 UB，使用 SIMD VF（asc_loadalign_postupdate + vsstb + +1 行 padding 防 Bank 冲突）完成 ND2NZ，再经 MTE3 搬入 L1 | 反例：实测 AI Core 内 BIU 仅在源和目的都连续时触发访存合并；“源连续、目的带 B_TOPK*32B stride 不连续”无法合并，导致 L2 带宽利用率极低并成为整体瓶颈 |
| `KS-PROF-001` | `L2` / **S** | `generic`<br>CANN `8.0+ / 9.0+` · `2026-12` | 使用 msprof / torch_npu.profiler 做优化前后对比或全链路热点排序时 | **Profiling 同名 OP Type 混叠统计与 WAIT_ANCHOR 假热点误归因**：优化前后对照组必须使用不同 OP Type 名称或独立采集进程目录；排序热点前先剔除 wait_ratio = Wait/(Total+Wait) > 0.95 且自身耗时 < 100 us 的等待锚点算子，并排查采集边界截断与未掩盖 AI_CPU 任务 | 反例：msprof 按 OP Type 聚合统计，同名 Kernel 会把优化前后数据混叠得出虚假加速/回退；将 WAIT_ANCHOR 小算子（wait_ratio > 0.95, < 100 us）误作主瓶颈会完全浪费调优轮次 |
| `KS-SYNC-001` | `L3` / **S** | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | Atlas A2/A3 分离架构 Mix 融合算子（1 AIC 配对 2 AIV），循环调用 Matmul 高阶 API Iterate 进行多轮分块计算 | **Mix 融合核默认误用同步 Iterate<true>() 引发每次迭代核间阻塞**：默认首选异步 mm.template Iterate<false>()（仅首次迭代发核间同步），配合双块环形 Workspace + CrossCoreSetFlag/CrossCoreWaitFlag 及 GetSubBlockIdx() 均分两个 AIV；仅在防地址踩踏且实测必需时回退 <true> | 反例：同步 Iterate<true>() 每次迭代都在 AIC 与 AIV 间往返发同步消息，导致 trace.json 出现高频锯齿状气泡、重叠因子显著偏低 |
| `KS-UB-001` | `L3` / **S** | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | UB 可用空间紧张（192 KiB 需同时容纳输入/输出/FP32 Cast 临时 Tensor），启用 BUFFER_NUM=2 后单次 DataCopy 搬运字节数被砍半并跌至远低于 16 KiB 饱和线 | **盲目开启 Double Buffer 导致单次 Tile 碎裂远低于 16 KiB**：禁止无条件默认开启 BUFFER_NUM=2；先核算双缓冲后单次 Tile 大小，优先用 TQueBind 省出一半 UB，并实测对比 BUFFER_NUM=1 与 2 的真机中位数耗时 | 反例：Tile 砍半过碎导致 DMA 发射次数翻倍，搬运带宽大幅掉坡，端到端耗时反慢于单缓冲大包搬运；仅在分块数 >= 2 且单包接近饱和线时双缓冲才有稳定正向收益 |

### 正向实证经验（`VERIFIED` — 附带量化收益与机理）

| ID | 证据 / 权重 | 硬件 / CANN / 复核 | 适用条件 `c` | 策略/禁忌 `s` | 实测正反例证据 `e` |
| :--- | :---: | :--- | :--- | :--- | :--- |
| `KS-A5-MTE2-001` | `L1` / **S** | `Ascend-950`, `Atlas-A5`<br>CANN `9.2+` · `2026-09` | Ascend 950 稀疏注意力或低比特量化 KV Cache Decoding（MTE2 issue queue=16，Cube I-Cache=32K / Vector=16K / VF=8K） | **Ascend 950 稀疏 KV 读取使用 gather2 + data/scale 同 token 排布 + VLOOP 控 icache**：① MTE2 设 burst_count=2（gather2）一次搬 2 个 token（参数由 SIMD VF 计算）；② 将单 token 的量化 data 与 scale 相邻排布，避免每 token 两次 MTE2；③ SIMD VF 用硬件循环 VLOOP 而非 #pragma unroll，并融合 main/drain loop 控制 I-Cache | 正例：配合 skip-scale 与 1C2V 流水排布，DeepSeek-V4.1 典型工况 Prefill 达 410 TFLOPS（95% 理论上限）、Decoding 达 360 TFLOPS（83% 理论上限） |
| `KS-ICACHE-001` | `L1` / **S** | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `9.0+` · `2026-12` | Ascend C Kernel 编译产物（单个核函数 .o / 指令段）膨胀接近或超过 32 KiB，尤其是多分支、多循环展开或重模板特化的核函数 | **将核函数 .o 体积压入 32 KiB L1 I-Cache 以内**：把 .o 体积作为每次改动的硬门禁指标，通过裁剪冗余分支、精简模板实例化、消除重复内联与拆分过重路径，将设备端 .o 严格压在 32 KiB L1 I-Cache 容量以内（禁止在 CANN 9.1.0 使用 __attribute__((noinline))） | 正例：v36 将关键核 .o 体积压到 22.2 KiB / 26.3 KiB（< 32 KiB）后，指令缓存抖动显著缓解，实测提速效果立竿见影 |
| `KS-TPL-001` | `L1` / **S** | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | Kernel 采用过多编译期模板槽位（如按 dtype / mode / align 笛卡尔积展开 7 个以上 slot），导致二进制膨胀、编译慢、分发分支重 | **缩减模板实例化槽位（7-slot → 4-slot / 2-slot）**：合并低差异或低频模板槽位，收敛至 4-slot 或 2-slot 主干路径，仅对实测性能差异显著的热路径保留独立特化 | 正例：从 7-slot 精简为 4-slot / 2-slot 后，明显降低设备端二进制膨胀与调度分派开销，并更易于满足 32 KiB L1 I-Cache 约束 |
| `KS-CUBE-001` | `L2` / **S** | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | 分离架构 Atlas A2/A3 上的 Matmul / C = A*B + D 累加、Bias 融合或量化随路写出场景 | **Matmul enAtomic=1 输出随路原子累加及 BT/FP Buffer + FixPipe 直融**：输出需与 GM 原矩阵相加时启用 enAtomic=1（mm.IterateAll(gm_d, 1) 或 mm.GetTensorC(gm_d, 1)）；Bias 经 BT Buffer（C2）直喂 Mmad；量化/Cast/ReLU 经 FP Buffer（C2PIPE2GM）+ FixPipe 随路融合 | 正例：官方实测 64×256×256 矩阵乘启用 enAtomic=1 后执行 cycle 降低 12.4%，并消除一次 GM->UB->GM 读改写放大 |
| `KS-DMA-001` | `L2` / **S** | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | Memory-Bound 算子（mte2_ratio / mte3_ratio 偏高），存在循环内逐行小包 DataCopy 或核间切分边界仅 32B 对齐 | **512B GM 突发对齐 + 单次 DataCopy >= 16 KiB 饱和线**：核间切分起始地址与行步长尽量按 512B 对齐；合并循环内碎搬为 2D DataCopy 或更大 Tile，保证单次搬运量尽量 >= 16 KiB；尾块非对齐使用 DataCopyPad | 正例：官方实测 512B 对齐相对 32B 对齐最高挽回 30% HBM 带宽；单次 DataCopy >= 16 KiB 时 UB<->HBM 双向均可逼近峰值带宽 |
| `KS-SCALAR-001` | `L2` / **S** | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | msprof op 显示 scalar_ratio 偏高，或 Kernel 类内部直接将 AscendC::TPipe pipe; 声明为成员变量 | **TPipe 严禁作为 Kernel 类成员，改由外层 __global__ 传入 TPipe***：在最外层 __global__ 核入口处定义 TPipe pipe;，仅通过 TPipe* pipeIn 指针参数注入 KernelOp::Init(..., TPipe* pipeIn)（严禁在循环内构造 TPipe） | 正例：官方实测 scalar_time 降低 17%；机理在于 TPipe 作为类成员触发全局指针别名假设，迫使编译器放弃类内 Scalar 成员的常量折叠与传播优化 |
| `KS-VEC-001` | `L2` / **S** | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | 需要把 UB 内一段连续向量 Buffer 归约为单个标量（如 Softmax / LayerNorm / RMSNorm 行归约）且 vec_ratio 占主导 | **连续 Buffer 归约最优指令组合：1×BlockReduceSum + 1×WholeReduceSum**：优先采用 1×BlockReduceSum + 1×WholeReduceSum 两步归约组合，替代多层或重复 WholeReduceSum；同时配合 SetMaskCount 消除非整拍手动头尾控制开销 | 正例：官方实测归约指令组合耗时排序为 1×BlockReduceSum + 1×WholeReduceSum（最快） > 3×BlockReduceSum > 2×WholeReduceSum |
| `KS-DMA-002` | `L3` / A | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | 纯搬运、Transpose 变体或原地可覆盖的逐元素算子，且输入输出 Queue 均在 UB 导致空间紧张 | **TQueBind 绑定 VECIN/VECOUT 实现 UB 原地复用**：使用 TQueBind<QuePosition::VECIN, QuePosition::VECOUT, BUFFER_NUM> 绑定输入输出队列，直接复用同一块 UB 空间完成计算与写出 | 正例：直接省出一半队列 UB 空间以放大单次 DMA Tile（更容易跨过 16 KiB 饱和线），同时消除多余的 LocalTensor->LocalTensor 搬移 |
| `KS-DMA-003` | `L3` / A | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | 静态确认输出张量与 Workspace 的每个元素都会被 Kernel 完整覆写（不依赖预先清零做 AtomicAdd 初值） | **全覆写输出算子移除多余 InitOutput / 全局 aclrtMemset**：删除多余的 Host 侧 aclrtMemset 与 Kernel/算子框架默认的 InitOutput 全局清零步骤 | 正例：对 Memory-Bound 大输出算子直接省去 1 次完整 HBM 写流量与额外启动开销 |
| `KS-L2-001` | `L3` / A | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | 输入总量 + 输出总量 > 目标芯片 L2Cache 容量（Atlas A2/A3 约 192 MB），或核间尾块不均度 Imbalance Ratio > 10% | **数据量超 192 MB 时按 L2 分 Pass 切分并跨 Pass 轮换尾块核分配**：外层按 L2Cache 大小切分多 Pass，让所有核协同消费同一片 L2 驻留数据；多 Pass 尾块采用轮换分配避免固定少数核每轮多算 | 正例：减少多核互相淘汰造成的 HBM 回落（L2 ~7 TB/s vs HBM ~1.6 TB/s），拉平全局核间耗时长尾 |
| `KS-VEC-003` | `L3` / A | `910B`, `Atlas-A2`, `Atlas-A3`<br>CANN `8.0+ / 9.0+` · `2026-12` | msprof op ResourceConflictRatio.csv 中 vec_bank_cflt_ratio 或 vec_bankgroup_cflt_ratio > 0.05（> 0.15 为严重） | **UB Bank / Bank Group 冲突超过 5% 时插入 +32B Padding**：检查跨行访存/转置/归约的 LocalTensor 行步长是否落入 512B（16×32B）冲突周期；在行尾插入 +32B Padding 或错开双操作数 UB 起始偏移 | 正例：打破同周期 Bank 撞车后可降低 Vector 流水线停顿，需配合实测确认新增 Padding 不引发 UB 溢出 |


---

## 官方技术文档、Profiling 与排障工具链

> 聚焦昇腾官方文档、性能剖析（msprof / msprof op）、内存与同步安全检查（msSanitizer）及精度定位（msProbe）核心工具链，主仓优先指向 GitCode 官方开发仓。（数据源：[`data/docs_and_tools.yaml`](data/docs_and_tools.yaml)）

| 权重 | 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |
| :---: | :--- | :---: | :--- | :--- | :--- |
| **S** | [华为昇腾官方文档中心（CANN / Ascend C / MindStudio / msProf）](https://www.hiascend.com/document) | `doc` | `910B`, `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `cann`, `ascend-c`, `msprof` | [CANN 8.0+ / 9.0+] 昇腾全栈官方文档 Web 门户入口（动态渲染）；离线查阅建议优先结合本地 knowledge/*.md 与 core_ops_and_dsl.yaml 中附带的 ReadTheDocs 静态文档。 |
| **S** | [Ascend/msprof（性能数据采集工具）](https://gitcode.com/Ascend/msprof)（[快照](https://github.com/Ascend/msprof)） | `tool` | `generic` | `msprof`, `profiling` | 官方命令行性能采集工具主仓，抓取 CANN 层与 NPU 硬件执行耗时、流水线占比及 HBM 带宽指标。 |
| **S** | [Ascend/msopprof（msOpProf 单算子实机与仿真流水分析）](https://gitcode.com/Ascend/msopprof)（[快照](https://github.com/Ascend/msopprof)） | `tool` | `910B`, `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `msprof`, `op-profiling`, `simulator` | 单算子级精细化剖析与仿真工具（CLI 入口为 msprof op / msprof op simulator），支持实机硬件指标采集、Roofline 与 Simulator 指令级流水瓶颈定位。 |
| **S** | [Ascend/mssanitizer（Ascend C 内存越界/竞态/死锁检查工具）](https://gitcode.com/Ascend/mssanitizer) | `tool` | `910B`, `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `sanitizer`, `debugging`, `ascend-c` | MindStudio Sanitizer 算子异常检测工具，用于定位 UB/GM 越界、非对齐访存、数据竞态与核间同步死锁。 |
| **S** | [Ascend/msprobe（MindStudio Probe 全场景精度比对定位工具）](https://gitcode.com/Ascend/msprobe)（[快照](https://github.com/Ascend/msprobe)） | `tool` | `910B`, `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `precision`, `debugging`, `llm-serving` | 全场景精度调试工具链，支持单算子与 vLLM/SGLang 推理场景的 Tensor/KV Cache Dump 与精度漂移定位。 |
| A | [Ascend/msprof-analyze（自动化性能对比与专家诊断 Advisor）](https://gitcode.com/Ascend/msprof-analyze)（[快照](https://github.com/Ascend/msprof-analyze)） | `tool` | `generic` | `msprof`, `profiling`, `advisor` | 官方 Profiling 自动化分析工具，提供性能基线对比、专家诊断 Advisor 与多卡通信瓶颈汇总。 |


---

## 生产级核心算子库、模板引擎与多前端 DSL

> 大模型训练/推理一线生产算子源码（CATLASS / ops-* / hcomm / vLLM-Ascend / sgl-kernel-npu / DeepGEMM-Ascend / DeepEP-Ascend / FlashMLA）、统一编译底座（PTO-ISA / PyPTO / AscendNPU-IR / DeepJIT）、跨硬件算法标杆及 Triton/TileLang 多前端生态。（数据源：[`data/core_ops_and_dsl.yaml`](data/core_ops_and_dsl.yaml)）

| 权重 | 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |
| :---: | :--- | :---: | :--- | :--- | :--- |
| **S** | [cann/catlass（昇腾版 CUTLASS 底层矩阵与融合模板库）](https://gitcode.com/cann/catlass) | `repo` | `Atlas-A2`, `Atlas-A3` | `catlass`, `gemm`, `fusion`, `attention` | CANN 官方线性代数模板库，白盒化控制 GM/L1/L0 数据搬运与 TileShape，覆盖 Cube/Vector 融合、HiFloat8 与 Flash-MLA。 |
| **S** | [cann/ops-transformer（官方大模型生产算子源码）](https://gitcode.com/cann/ops-transformer) | `repo` | `Atlas-A2`, `Atlas-A3` | `attention`, `moe`, `ascend-c`, `llm` | CANN 开源 Transformer 核心算子库，收录 FlashAttention 变体、MegaMoE 等生产级大模型融合算子实现。 |
| **S** | [cann/ops-nn（官方神经网络与低比特量化算子库）](https://gitcode.com/cann/ops-nn) | `repo` | `Atlas-A2`, `Atlas-A3` | `quantization`, `fp8`, `fp4`, `ascend-c` | CANN 开源基础神经网络算子库，包含动态低比特量化与 FP8 / MXFP8 / MXFP4 融合算子及 JIT 扩展。 |
| **S** | [cann/pto-isa（昇腾并行 Tile 虚拟指令集 PTO-ISA）](https://gitcode.com/cann/pto-isa) | `repo` | `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `pto-isa`, `tile`, `dsl`, `compiler` | [CANN 9.0+] CANN 官方 Parallel Tile Operation 虚拟指令集（90+ Tile 指令），是 PyPTO 与 TileLang 跨昇腾硬件代际统一降维的核心底座。 |
| **S** | [cann/pypto（CANN 官方 PTO 高性能 Tile 编程框架）](https://gitcode.com/cann/pypto) | `repo` | `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `pypto`, `pto-isa`, `tile`, `dsl`, `compiler` | [CANN 9.0+] CANN 官方基于 PTO 范式的高性能 Tile 编程框架与多级 IR 系统，面向复杂融合算子与多代昇腾硬件统一开发。 |
| **S** | [Ascend/AscendNPU-IR（BiSheng MLIR 开放编译器中间表示）](https://gitcode.com/Ascend/ascendnpu-ir)（[快照](https://github.com/Ascend/AscendNPU-IR)） | `repo` | `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `compiler`, `mlir`, `bisheng`, `ir` | [CANN 9.0+] 基于 MLIR 的昇腾开放编译器 IR（BiSheng IR），桥接 Triton/TileLang/PyPTO 等多前端 DSL 与底层昇腾指令生成。 |
| **S** | [cann/hcomm（CANN 官方底层集合通信库）](https://gitcode.com/cann/hcomm) | `repo` | `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `comm-overlap`, `hccl`, `mc2`, `moe` | CANN 底层集合通信库，支撑 HCCL、MoE/TP 通算重叠（MC2）及 Ascend 950 UBMEM/URMA 通信原语。 |
| **S** | [vllm-project/vllm-ascend（工业界推理生产算子插件）](https://github.com/vllm-project/vllm-ascend) | `repo` | `Atlas-A2`, `Atlas-A3` | `llm-serving`, `mla`, `moe`, `mc2`, `quantization` | vLLM 官方昇腾后端插件，集中了 PagedAttention、MLA、MoE 通算掩盖（MC2）与 W4A8/MXFP4 推理融合实践；文档：https://vllm-ascend.readthedocs.io/en/latest/ ｜ 开发者指南：docs/source/developer_guide |
| **S** | [sgl-project/sgl-kernel-npu（SGLang 昇腾生产级推理算子库）](https://github.com/sgl-project/sgl-kernel-npu) | `repo` | `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `llm-serving`, `ascend-c`, `triton`, `tilelang`, `moe` | SGLang 官方昇腾 NPU Kernel 库，采用 Ascend C AOT 与 Triton/TileLang JIT 混合算子注册机制，覆盖 MLA/MoE/MTP 等前沿推理核。 |
| **S** | [deepseek-ai/DeepGEMM-Ascend（昇腾 Ascend 950 / A5 极致矩阵乘库）](https://github.com/deepseek-ai/DeepGEMM-Ascend) | `repo` | `Ascend-950`, `Atlas-A5` | `gemm`, `ascend-c`, `optimization`, `fp8`, `fp4` | [CANN 9.3+] DeepSeek 开源的昇腾 Ascend 950（Atlas A5）极致矩阵乘库，支持 BF16/FP8/FP4 GEMM、MQA logits 与 MegaMoE，采用稀疏数据加载与协程流水线（硬隔离：不可直接照搬至 910B/A2）。 |
| **S** | [deepseek-ai/DeepEP-Ascend（昇腾 Ascend 950 / A5 MoE EP 通信库）](https://github.com/deepseek-ai/DeepEP-Ascend) | `repo` | `Ascend-950`, `Atlas-A5` | `moe`, `comm-overlap`, `hccl`, `fp8` | [CANN 9.2+] DeepSeek 面向华为 Ascend 950（Atlas A5）的高性能 MoE EP 通信库，API 对齐 DeepEP，基于 Ascend C + HCOMM/UBMEM/URMA 实现 FP8 dispatch 与延迟 epilogue（硬隔离：仅验证于 Ascend 950，不可照搬至 910B/A2）。 |
| **S** | [deepseek-ai/FlashMLA（MLA / 稀疏 Attention 融合内核库，原生支持昇腾 950）](https://github.com/deepseek-ai/FlashMLA) | `repo` | `Ascend-950`, `Atlas-A5`, `nvidia-gpu` | `mla`, `attention`, `sparse-attention`, `fusion` | [CANN 9.2+] DeepSeek 高性能 Attention/MLA 内核库，已原生支持华为昇腾 Ascend 950（Atlas A5）稀疏 Prefill/Decode 与 fused norm+RoPE+attention+RoPE+cast 融合核（Prefill 425 TFlops / 98.5% 峰值，Decode 372 TFlops / 86.1% 峰值）；注意 main 分支仅面向 Ascend 950 与 Blackwell，不适用于 910B/A2/A3。 |
| **S** | [triton-lang/triton-ascend（官方 Triton-Ascend 上游主仓）](https://github.com/triton-lang/triton-ascend) | `repo` | `910B`, `Atlas-A2`, `Atlas-A3` | `triton`, `dsl`, `compiler` | 原 Ascend/triton-ascend 已迁入 Triton 上游官方组织并持续活跃更新，将 Python Triton Block 模型编译降维至昇腾 NPU；官方文档：https://triton-ascend.readthedocs.io/en/latest/（样例教程可参考 Ascend/triton-ascend-ops） |
| **S** | [tile-ai/tilelang-ascend（TileLang 昇腾后端集成层）](https://github.com/tile-ai/tilelang-ascend) | `repo` | `910B`, `Atlas-A2` | `tilelang`, `dsl`, `gemm`, `attention` | 将 TileLang 原语映射至昇腾 Cube/Vector 单元与片上缓存流水线，覆盖 GEMM、Vector 与 FlashAttention；主仓：https://github.com/tile-ai/tilelang ｜ 文档：https://tilelang.com/ |
| A | [flagos-ai/FlagGems（跨硬件 Triton 大模型算子库，原生适配昇腾）](https://github.com/flagos-ai/FlagGems) | `repo` | `910B`, `Atlas-A2`, `Atlas-A3`, `cross-platform` | `triton`, `ops`, `llm`, `quantization` | 基于 Triton 实现的高性能大模型通用算子库（原 FlagOpen/FlagGems），通过多级算子路由原生适配昇腾，覆盖 Gated RMSNorm、RoPE、MoE 路由与量化原语。 |
| A | [cann/ops-math（CANN 官方基础数学与归约算子库）](https://gitcode.com/cann/ops-math) | `repo` | `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `math`, `reduction`, `ascend-c` | CANN 开源基础数学、归约、类型转换与形状变换核心算子库，补齐 ops-transformer 与 ops-nn 之外的官方基础算子参考。 |
| A | [deepseek-ai/DeepJIT（轻量级 xPU 内核运行时 JIT 编译库）](https://github.com/deepseek-ai/DeepJIT) | `repo` | `Ascend-950`, `Atlas-A5`, `cross-platform` | `jit`, `compiler`, `ascend-c` | DeepSeek 轻量级 xPU 内核运行时 JIT 编译库，是 DeepGEMM-Ascend 与 DeepEP-Ascend 的共同动态编译底座。 |
| A | [deepseek-ai/DeepSelect（DSA TopK 筛选与采样内核参考）](https://github.com/deepseek-ai/DeepSelect) | `repo` | `cross-platform`, `methodology-ref` | `sparse-attention`, `topk`, `sampling` | DeepSeek Sparse Attention（DSA）TopK 索引筛选与采样内核参考实现。 |
| A | [NVIDIA/cutlass（CUTLASS 与 CuTe DSL 底层模板标杆）](https://github.com/NVIDIA/cutlass) | `repo` | `nvidia-gpu`, `methodology-ref` | `gemm`, `dsl`, `cute`, `benchmark` | 高性能线性代数模板库及 Python 嵌入式 CuTe DSL 行业标杆，理解现代 Tile/Layout 抽象与昇腾 CATLASS 设计理念的必读参照。 |
| A | [deepseek-ai/DeepEP（MoE Expert Parallelism 通算协同标杆，NVIDIA 版）](https://github.com/deepseek-ai/DeepEP) | `repo` | `nvidia-gpu`, `methodology-ref` | `moe`, `comm-overlap`, `benchmark` | NVIDIA 版 MoE 专家并行低延迟/高吞吐通信库标杆（仅作算法参照；Ascend 950 原生实现见上方 deepseek-ai/DeepEP-Ascend）。 |
| A | [flashinfer-ai/flashinfer（工业界 LLM Serving Attention 与采样核标杆）](https://github.com/flashinfer-ai/flashinfer) | `repo` | `nvidia-gpu`, `methodology-ref` | `attention`, `llm-serving`, `paged-attention`, `benchmark` | 大模型推理 Attention/Paged KV Cache/变长批处理与采样内核行业标杆，跨硬件借鉴推理调度与融合设计。 |


---

## 核心 AI 算子与硬件架构论文

> 精选聚焦 Attention / MLA / NSA、非对称硬件异步流水、MoE 通算重叠、低比特混合精度矩阵乘与昇腾超节点架构的高权威论文（已剔除 LLM-for-Kernel 元论文、评测基准与已被 FA4 覆盖的早期 FA3）。（数据源：[`data/papers.yaml`](data/papers.yaml)）

| 权重 | 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |
| :---: | :--- | :---: | :--- | :--- | :--- |
| **S** | [FlashAttention-4: Algorithm and Kernel Pipelining Co-Design for Asymmetric Hardware Scaling](https://arxiv.org/abs/2603.05451) | `paper` | `nvidia-gpu`, `methodology-ref` | `attention`, `async-pipeline`, `asymmetric-scaling`, `cute-dsl` | 针对矩阵算力与特殊函数/访存带宽非对称扩展提出异步流水与软件 exp 多项式近似，与昇腾 AIC 强/AIV 受限痛点高度同构。 |
| **S** | [DeepSeek-V3 Technical Report（MLA / 细粒度 FP8 / DualPipe 通算重叠）](https://arxiv.org/abs/2412.19437) | `paper` | `cross-platform` | `mla`, `fp8`, `moe`, `comm-overlap` | 定义当代大模型算子三大核心战场：MLA 压缩注意力、细粒度 FP8 矩阵乘与 MoE 双流水通算重叠。 |
| **S** | [W4A16 Mixed-Precision Matrix Multiplication on Decoupled Architecture: Kernel Design and Memory Bottleneck Analysis for Ascend NPUs](https://arxiv.org/abs/2601.16536) | `paper` | `910B`, `Atlas-A2` | `gemm`, `quantization`, `memory-bottleneck` | 针对 AIC/AIV 分离架构剖析 W4A16 混合精度矩阵乘的访存瓶颈，给出反量化与 Cube 协同的高效 Kernel 设计。 |
| A | [Native Sparse Attention: Hardware-Aligned and Natively Trainable Sparse Attention](https://arxiv.org/abs/2502.11089) | `paper` | `cross-platform` | `attention`, `sparse-attention`, `hardware-aligned` | DeepSeek 提出的硬件对齐原生稀疏注意力（NSA），通过块级压缩/选择/滑窗访存大幅提升长上下文算子硬件利用率。 |
| A | [Serving Large Language Models on Huawei CloudMatrix384](https://arxiv.org/abs/2506.12708) | `paper` | `Atlas-A3` | `architecture`, `llm-serving`, `cluster` | 系统性介绍华为 CloudMatrix384 超节点架构、多 Die 互联带宽特性及大模型推理通信/算子协同优化。 |


---

## 深度技术报告与架构解析博客

> 精选剖析昇腾微架构流水、Cube/Vector 协同与非对称硬件算子设计的一手深度技术报告与权威博客，拒绝大体积二进制与纯 Agent 流程文。（数据源：[`data/deep_dives.yaml`](data/deep_dives.yaml)）

| 权重 | 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |
| :---: | :--- | :---: | :--- | :--- | :--- |
| **S** | [DeepSeek FlashMLA 昇腾 950 稀疏注意力前向算法与流水优化深度报告](https://github.com/deepseek-ai/FlashMLA/blob/main/docs/20260930-ascend-prefill-deep-dive-zh.md)（[快照](https://github.com/deepseek-ai/FlashMLA/blob/main/docs/20260930-ascend-prefill-deep-dive.md)） | `doc` | `Ascend-950`, `Atlas-A5` | `attention`, `mla`, `sparse-attention`, `pipeline`, `aic-aiv` | [CANN 9.2+] DeepSeek 一手中文技术报告，深度拆解 Ascend 950 稀疏 Attention 的算存比建模、1C2V 核配比决策、L0C 不可原地 rescale 应对、skip-scale online softmax、MTE2 16 请求队列上限与稀疏 KV ND2NZ 策略。 |
| A | [FlashAttention-4 官方技术博客（Tri Dao：非对称扩展、异步流水与 CuTe DSL）](https://tridao.me/blog/2026/flash4/) | `blog` | `nvidia-gpu`, `methodology-ref` | `attention`, `async-pipeline`, `cute-dsl` | 拆解 FA4 针对算力/SFU/带宽非对称扩展设计的异步流水线与软件指数近似，是理解昇腾 AIC/AIV 协同调优的优质跨平台读物。 |
