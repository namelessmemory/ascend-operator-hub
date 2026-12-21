# Ascend Operator Hub（V4：昇腾 AI 算子调优参考知识库）

> **纯参考知识库 + 离线微架构与模式手册 + 硬件代际硬隔离**：本仓专为 AI Agent 与算子工程师**查阅参考**而构建，不预设全流程自动调优闭环或防作弊治理指令，也不存放大体积 PDF / PPT 二进制文件。

当前共收录 **37** 条已核验外部链接（**Tier S 核心首选：23** ｜ **Tier A 重要参考：14**），覆盖 **4** 个专题，并配套 **6** 篇本地离线技术参考文档。新增/剔除准则与硬件隔离规范见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 本地离线参考知识与检索入口

- **Agent 检索引导**：[`AGENTS.md`](AGENTS.md)（参考库定位、检索命令与硬件标签说明）
- **离线微架构与算子模式手册（`knowledge/`）**：
  - [`knowledge/hardware_specs.md`](knowledge/hardware_specs.md) — AIC/AIV 1:2 分离架构、910B 片上存储预算（192 KiB UB）、Ascend 950 / A5 架构差异与代际硬隔离矩阵
  - [`knowledge/msopprof_diagnosis.md`](knowledge/msopprof_diagnosis.md) — `msprobe` / `mssanitizer` / `msprof op` / `msprof-analyze` 工具速查、流水线单元、症状诊断矩阵与 Roofline 指标
  - [`knowledge/ascendc_pitfalls.md`](knowledge/ascendc_pitfalls.md) — 32B/512B 对齐、双缓冲 UB 减半、ND/NZ 布局、`TQue`/同步死锁、FP32 累加与 CUDA→昇腾移植陷阱
  - [`knowledge/gemm_and_layout.md`](knowledge/gemm_and_layout.md) — Cube 流水线分块、`FRACTAL_NZ` 布局、FixPipe 融合、L2 Swizzle 与 Grouped/MoE GEMM 模式
  - [`knowledge/attention_mla_fusion.md`](knowledge/attention_mla_fusion.md) — AIC/AIV 非对称流水、Online Softmax 与 skip-scale、1C2V vs 1C1V 权衡、MLA/DSA 稀疏访存与融合
  - [`knowledge/moe_comm_and_quant.md`](knowledge/moe_comm_and_quant.md) — MoE EP 通算重叠（A2/A3 `MC2` vs A5 `HCOMM`/`UBMEM`/`URMA`）与低比特量化（`W4A16`/`FP8`/`HiF8`/`MXFP4`）
- **确定性检索 CLI（零第三方依赖）**：
  - 查外部索引：`python scripts/query_hub.py --soc Atlas-A2 --topic mla --include-ref`
  - 查本地离线手册：`python scripts/query_hub.py --scope knowledge --keyword "skip-scale"`
  - 联合检索（JSON）：`python scripts/query_hub.py --scope all --soc Atlas-A5 --keyword "DeepEP" --json`

## 收录原则与硬件隔离标签规范

- **只留高权威算子知识**：聚焦 Attention / MLA / DSA / NSA、GEMM / Grouped GEMM、MoE 通算重叠（`MC2` / `DeepEP-Ascend`）、FP8 / HiF8 / FP4 / W4A16 低比特量化、CANN 开源底座与 DSL（`catlass` / `ops-*` / `hcomm` / `pto-isa` / `pypto` / `AscendNPU-IR` / `triton-ascend` / `tilelang-ascend` / `DeepGEMM-Ascend` / `FlashMLA` / `vllm-ascend` / `sgl-kernel-npu`），以及 `msprof` / `msopprof` / `msSanitizer` / `msProbe` 工具链。
- **严格剥离流程噪音**：不收录全流程 Agent 工作流 Skill、LLM-for-Kernel / RL 自动写核论文、评测基准元论文、个人二手打包案例仓与已被替代的早期基线（如 FA3）。
- **硬件代际与跨平台硬隔离标签（`soc`）**：
  - 昇腾硬件：`910B` / `Atlas-A2`、`910C` / `Atlas-A3`、`Ascend-950` / `Atlas-A5`（`DeepGEMM-Ascend`、`DeepEP-Ascend`、`FlashMLA` main 分支仅面向 `Ascend-950` / CANN 9.2+–9.3+，不可直接套用至 `910B` / `Atlas-A2` / `Atlas-A3`）
  - 非昇腾算法参照：`nvidia-gpu` + `methodology-ref`（仅作算法/架构参照，不可直接编译于昇腾）
  - 通用标签：`cross-platform`（跨硬件理论/标准）、`generic`（与具体 SoC 无关的通用工具）
- **人机共读 + 防失效**：`data/*.yaml` 为外部索引唯一数据源（`README.md` 由 `scripts/build_readme.py` 自动生成并校验重复 URL），易失效外链请补充 `archive_url` 快照。

## 目录导航

1. **官方技术文档、Profiling 与排障工具链**（`6` 条：S=`5` / A=`1`）— 数据源：[`data/docs_and_tools.yaml`](data/docs_and_tools.yaml)
2. **生产级核心算子库、模板引擎与多前端 DSL**（`24` 条：S=`14` / A=`10`）— 数据源：[`data/core_ops_and_dsl.yaml`](data/core_ops_and_dsl.yaml)
3. **核心 AI 算子与硬件架构论文**（`5` 条：S=`3` / A=`2`）— 数据源：[`data/papers.yaml`](data/papers.yaml)
4. **深度技术报告与架构解析博客**（`2` 条：S=`1` / A=`1`）— 数据源：[`data/deep_dives.yaml`](data/deep_dives.yaml)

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
| **S** | [triton-lang/triton-ascend（官方 Triton-Ascend 上游主仓）](https://github.com/triton-lang/triton-ascend) | `repo` | `910B`, `Atlas-A2`, `Atlas-A3` | `triton`, `dsl`, `compiler` | 原 Ascend/triton-ascend 已迁入 Triton 上游官方组织并持续活跃更新，将 Python Triton Block 模型编译降维至昇腾 NPU；官方文档：https://triton-ascend.readthedocs.io/en/latest/ |
| **S** | [tile-ai/tilelang-ascend（TileLang 昇腾后端集成层）](https://github.com/tile-ai/tilelang-ascend) | `repo` | `910B`, `Atlas-A2` | `tilelang`, `dsl`, `gemm`, `attention` | 将 TileLang 原语映射至昇腾 Cube/Vector 单元与片上缓存流水线，覆盖 GEMM、Vector 与 FlashAttention；主仓：https://github.com/tile-ai/tilelang ｜ 文档：https://tilelang.com/ |
| A | [flagos-ai/FlagGems（跨硬件 Triton 大模型算子库，原生适配昇腾）](https://github.com/flagos-ai/FlagGems) | `repo` | `910B`, `Atlas-A2`, `Atlas-A3`, `cross-platform` | `triton`, `ops`, `llm`, `quantization` | 基于 Triton 实现的高性能大模型通用算子库（原 FlagOpen/FlagGems），通过多级算子路由原生适配昇腾，覆盖 Gated RMSNorm、RoPE、MoE 路由与量化原语。 |
| A | [cann/ops-math（CANN 官方基础数学与归约算子库）](https://gitcode.com/cann/ops-math) | `repo` | `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `math`, `reduction`, `ascend-c` | CANN 开源基础数学、归约、类型转换与形状变换核心算子库，补齐 ops-transformer 与 ops-nn 之外的官方基础算子参考。 |
| A | [deepseek-ai/DeepJIT（轻量级 xPU 内核运行时 JIT 编译库）](https://github.com/deepseek-ai/DeepJIT) | `repo` | `Ascend-950`, `Atlas-A5`, `cross-platform` | `jit`, `compiler`, `ascend-c` | DeepSeek 轻量级 xPU 内核运行时 JIT 编译库，是 DeepGEMM-Ascend 与 DeepEP-Ascend 的共同动态编译底座。 |
| A | [deepseek-ai/DeepSelect（DSA TopK 筛选与采样内核参考）](https://github.com/deepseek-ai/DeepSelect) | `repo` | `cross-platform`, `methodology-ref` | `sparse-attention`, `topk`, `sampling` | DeepSeek Sparse Attention（DSA）TopK 索引筛选与采样内核参考实现。 |
| A | [NVIDIA/cutlass（CUTLASS 与 CuTe DSL 底层模板标杆）](https://github.com/NVIDIA/cutlass) | `repo` | `nvidia-gpu`, `methodology-ref` | `gemm`, `dsl`, `cute`, `benchmark` | 高性能线性代数模板库及 Python 嵌入式 CuTe DSL 行业标杆，理解现代 Tile/Layout 抽象与昇腾 CATLASS 设计理念的必读参照。 |
| A | [deepseek-ai/DeepEP（MoE Expert Parallelism 通算协同标杆，NVIDIA 版）](https://github.com/deepseek-ai/DeepEP) | `repo` | `nvidia-gpu`, `methodology-ref` | `moe`, `comm-overlap`, `benchmark` | NVIDIA 版 MoE 专家并行低延迟/高吞吐通信库标杆（仅作算法参照；Ascend 950 原生实现见上方 deepseek-ai/DeepEP-Ascend）。 |
| A | [Ascend/pytorch（TorchNPU 昇腾 PyTorch 适配主仓）](https://github.com/Ascend/pytorch) | `repo` | `910B`, `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `pytorch`, `torch-npu`, `integration` | 昇腾 PyTorch 官方适配插件主仓，自定义 Ascend C/Triton 算子接入 PyTorch 运行时、图编译与流管理参考。 |
| A | [Ascend/op-plugin（TorchNPU 官方算子注册与调度插件仓）](https://github.com/Ascend/op-plugin) | `repo` | `910B`, `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `pytorch`, `op-plugin`, `aclnn`, `ascend-c` | 查看 PyTorch ATen 算子到 aclnn / Ascend C 算子的官方绑定、Shape 推导与分发实现范式。 |
| A | [Ascend/triton-ascend-ops（官方 Triton-Ascend 算子样例与调优实践）](https://github.com/Ascend/triton-ascend-ops) | `repo` | `910B`, `Atlas-A2` | `triton`, `ops`, `samples` | 官方 Triton-Ascend 算子实现集合与最佳调优实践（含 UB 容量约束、对角线 Grid 调度与双缓冲示例）；官方教程目录：tutorial/ |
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
