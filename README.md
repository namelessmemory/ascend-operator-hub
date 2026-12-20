# Ascend Operator Hub（昇腾 AI 算子前沿知识库 V2）

> **高信噪比、结构化网址驱动的 AI 算子核心知识库**：不存放大体积 PDF / PPT 二进制文件，只收录当下 AI 大模型训练/推理中权重最高的前沿论文、生产级算子库、Profiling/排障工具链与 Agent Skills。

当前共收录 **35** 条已核验链接（**Tier S 必读核心：27** ｜ **Tier A 重要参考：8**），覆盖 **5** 个专题。新增/剔除准则与 30 秒免 Clone 录入教程见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 收录铁律（高权重 AI 负载 / 去冗杂原则）

- **只留高权重**：优先覆盖 Attention / MLA、GEMM / Grouped GEMM、MoE 通算重叠（MC2 / DeepEP）、FP8 / FP4 / W4A16 低比特量化、CATLASS / Triton-Ascend / TileLang、`msprof` / `msSanitizer` / `msProbe`，以及 LLM-for-Kernel 基准与官方 Agent Skill。
- **坚决做减法**：拒绝传统 HPC 科学计算（如并行前缀和 / FP32 近似）、底层 Profiler 二次开发接口、入门大杂烩与高度重复综述；每条资源必须标明 `tier: S | A`。
- **人机共读 + 防失效**：`data/*.yaml` 为唯一数据源（`README.md` 由 `scripts/build_readme.py` 自动生成并按权重排序），易失效外链建议补充 `archive_url` 快照。

## 目录导航

1. **官方技术文档、Profiling 与排障工具链**（`6` 条：S=`6` / A=`0`）— 数据源：[`data/docs_and_tools.yaml`](data/docs_and_tools.yaml)
2. **生产级核心算子库、模板引擎与多前端 DSL**（`12` 条：S=`10` / A=`2`）— 数据源：[`data/core_ops_and_dsl.yaml`](data/core_ops_and_dsl.yaml)
3. **Agent Skills 与算子调优方法论**（`4` 条：S=`2` / A=`2`）— 数据源：[`data/skills.yaml`](data/skills.yaml)
4. **前沿学术论文（核心 AI 负载与 LLM-for-Kernel）**（`13` 条：S=`9` / A=`4`）— 数据源：[`data/papers.yaml`](data/papers.yaml)
5. **PPT 讲义、分享视频与深度博客**（`0` 条：S=`0` / A=`0`）— 数据源：[`data/ppts_and_talks.yaml`](data/ppts_and_talks.yaml)

---

## 官方技术文档、Profiling 与排障工具链

> 聚焦昇腾算子性能剖析（msprof/msOpProf）、内存与同步安全检查（msSanitizer）及精度定位（msProbe）核心工具链。（数据源：[`data/docs_and_tools.yaml`](data/docs_and_tools.yaml)）

| 权重 | 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |
| :---: | :--- | :---: | :--- | :--- | :--- |
| **S** | [华为昇腾官方文档中心（CANN / Ascend C / MindStudio / msProf）](https://www.hiascend.com/document) | `doc` | `910B`, `Atlas-A2`, `Atlas-A3` | `cann`, `ascend-c`, `msprof` | [CANN 8.0+] 昇腾全栈官方文档总入口，包含 CANN 编程指南、Ascend C 算子开发与 MindStudio/msProf 性能调优手册。 |
| **S** | [Ascend/msprof（性能数据采集工具）](https://github.com/Ascend/msprof) | `tool` | `generic` | `msprof`, `profiling` | 官方命令行性能采集工具仓，抓取 CANN 层与 NPU 硬件执行耗时、流水线占比及 HBM 带宽指标。 |
| **S** | [Ascend/msopprof（msOpProf 单算子实机与仿真流水分析）](https://github.com/Ascend/msopprof) | `tool` | `910B`, `Atlas-A2`, `Atlas-A3` | `msprof`, `op-profiling`, `simulator` | 单算子级精细化剖析与仿真工具，支持实机硬件指标采集与 Simulator 指令级流水瓶颈定位。 |
| **S** | [Ascend/msprof-analyze（自动化性能对比与专家诊断 Advisor）](https://github.com/Ascend/msprof-analyze) | `tool` | `generic` | `msprof`, `profiling`, `advisor` | 官方 Profiling 自动化分析工具，提供性能基线对比、专家诊断 Advisor 与多卡通信瓶颈汇总。 |
| **S** | [Ascend/mssanitizer（Ascend C 内存越界/竞态/死锁检查工具）](https://gitcode.com/Ascend/mssanitizer) | `tool` | `910B`, `Atlas-A2`, `Atlas-A3` | `sanitizer`, `debugging`, `ascend-c` | MindStudio Sanitizer 算子异常检测工具，用于定位 UB/GM 越界、数据竞态与核间同步死锁。 |
| **S** | [Ascend/msprobe（MindStudio Probe 全场景精度比对定位工具）](https://github.com/Ascend/msprobe) | `tool` | `910B`, `Atlas-A2`, `Atlas-A3` | `precision`, `debugging`, `llm-serving` | 全场景精度调试工具链，支持单算子与 vLLM/SGLang 推理场景的 Tensor/KV Cache Dump 与精度漂移定位。 |


---

## 生产级核心算子库、模板引擎与多前端 DSL

> 大模型训练/推理一线生产算子源码（CATLASS / ops-transformer / ops-nn / vLLM-Ascend）、跨硬件算子标杆及 Triton/TileLang 多前端生态。（数据源：[`data/core_ops_and_dsl.yaml`](data/core_ops_and_dsl.yaml)）

| 权重 | 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |
| :---: | :--- | :---: | :--- | :--- | :--- |
| **S** | [cann/catlass（昇腾版 CUTLASS 底层矩阵与融合模板库）](https://gitcode.com/cann/catlass) | `repo` | `Atlas-A2`, `Atlas-A3` | `catlass`, `gemm`, `fusion`, `attention` | CANN 官方线性代数模板库，白盒化控制 GM/L1/L0 数据搬运与 TileShape，覆盖 Cube/Vector 融合、HiFloat8 与 Flash-MLA。 |
| **S** | [cann/ops-transformer（官方大模型生产算子源码）](https://gitcode.com/cann/ops-transformer) | `repo` | `Atlas-A2`, `Atlas-A3` | `attention`, `moe`, `ascend-c`, `llm` | CANN 开源 Transformer 核心算子库，收录 FlashAttention 变体、MegaMoE 等生产级大模型融合算子实现。 |
| **S** | [cann/ops-nn（官方神经网络与低比特量化算子库）](https://gitcode.com/cann/ops-nn) | `repo` | `Atlas-A2`, `Atlas-A3` | `quantization`, `fp8`, `fp4`, `ascend-c` | CANN 开源基础神经网络算子库，包含动态低比特量化与 FP8 / MXFP8 / MXFP4 融合算子及 JIT 扩展。 |
| **S** | [vllm-project/vllm-ascend（工业界推理生产算子插件）](https://github.com/vllm-project/vllm-ascend) | `repo` | `Atlas-A2`, `Atlas-A3` | `llm-serving`, `mla`, `moe`, `mc2`, `quantization` | vLLM 官方昇腾后端插件，集中了 PagedAttention、MLA、MoE 通算掩盖（MC2）与 W4A8/MXFP4 推理融合实践。 |
| **S** | [deepseek-ai/DeepGEMM-Ascend（昇腾 NPU 高效矩阵乘参考实现）](https://github.com/deepseek-ai/DeepGEMM-Ascend) | `repo` | `910B`, `Atlas-A2` | `gemm`, `ascend-c`, `optimization` | DeepSeek 开源的昇腾 NPU 高效矩阵乘 Kernel 参考实现，展示极限切分与片上流水编排技巧。 |
| **S** | [Ascend/triton-ascend（官方 Triton-Ascend 编译器与后端适配）](https://github.com/Ascend/triton-ascend) | `repo` | `910B`, `Atlas-A2` | `triton`, `dsl`, `compiler` | 华为昇腾官方 Triton 编译器适配仓库，将 Python Triton Block 编程模型编译降维至昇腾 NPU 执行。 |
| **S** | [tile-ai/tilelang-ascend（TileLang 昇腾后端集成层）](https://github.com/tile-ai/tilelang-ascend) | `repo` | `910B`, `Atlas-A2` | `tilelang`, `dsl`, `gemm`, `attention` | 将 TileLang 原语映射至昇腾 Cube/Vector 单元与片上缓存流水线，覆盖 GEMM、Vector 与 FlashAttention。 |
| **S** | [HyosungSink/CANN-AscendC-optimization-Cases（67 个 CANN 9.0+ 优化案例）](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases) | `repo` | `Atlas-A2`, `Atlas-A3` | `ascend-c`, `cases`, `optimization` | [CANN 9.0+] 收录 67 个面向 Atlas A2/A3 的 Ascend C 算子源码与多轮实测优化记录，适合对照学习高频算子切分套路。 |
| **S** | [deepseek-ai/FlashMLA（MLA 融合 Attention Kernel 行业标杆）](https://github.com/deepseek-ai/FlashMLA) | `repo` | `cross-platform` | `mla`, `attention`, `benchmark` | Multi-head Latent Attention 极致优化内核标杆实现，跨硬件理解 KV 压缩解码访存模式的必读源码。 |
| **S** | [deepseek-ai/DeepEP（MoE Expert Parallelism 通算协同标杆）](https://github.com/deepseek-ai/DeepEP) | `repo` | `cross-platform` | `moe`, `comm-overlap`, `benchmark` | MoE 专家并行低延迟/高吞吐通信库标杆，是设计昇腾 MC2 与通算重叠 Kernel 的重要算法参照。 |
| A | [Ascend/triton-ascend-ops（官方 Triton-Ascend 算子样例与调优实践）](https://github.com/Ascend/triton-ascend-ops) | `repo` | `910B`, `Atlas-A2` | `triton`, `ops`, `samples` | 官方 Triton-Ascend 算子实现集合与最佳调优实践（含 UB 容量约束、对角线 Grid 调度与双缓冲示例）。 |
| A | [tile-ai/tilelang（TileLang 高性能算子 DSL 主仓）](https://github.com/tile-ai/tilelang) | `repo` | `cross-platform` | `tilelang`, `dsl`, `compiler` | 基于 TVM 构建的高性能算子编程 DSL 主仓库，提供统一张量切分、显式流水与多硬件后端基础设施。 |


---

## Agent Skills 与算子调优方法论

> 精选高信噪比昇腾官方/高校 Agent Skills，以及经实证检验的跨平台 Kernel 优化方法论。（数据源：[`data/skills.yaml`](data/skills.yaml)）

| 权重 | 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |
| :---: | :--- | :---: | :--- | :--- | :--- |
| **S** | [Ascend/agent-skills（华为昇腾官方 Agent Skills 套件）](https://github.com/Ascend/agent-skills) | `skill` | `910B`, `Atlas-A2`, `Atlas-A3` | `agent-skill`, `ascend-c`, `profiling`, `precision` | 覆盖 Ascend C 性能/精度/msSanitizer 排查、CATLASS、Triton-Ascend 与 Profiling 异常归因的官方 Skill 集。 |
| **S** | [DAGroup-PKU/ResearchBoost-Agent（北京大学 Ascend C 调优 Skill）](https://github.com/DAGroup-PKU/ResearchBoost-Agent) | `skill` | `Atlas-A2`, `Atlas-A3` | `agent-skill`, `ascend-c`, `pipeline` | 提出 4 层流水分析模型、零仿真重叠因子（Overlap Factor）及 Atlas A2/A3 与 A5 代际硬隔离方法。 |
| A | [mit-han-lab/KernelWiki（跨平台实证主义 Kernel 调优知识库）](https://github.com/mit-han-lab/KernelWiki) | `skill` | `cross-platform` | `methodology`, `kernel-opt` | 强调实证主义调优准则：一切历史经验仅作先验线索并标注硬件/版本边界，冲突时永远以目标机实测为准。 |
| A | [NVIDIA/TileGym（Question-Gated 检索与实测优先 Agent 方法论）](https://github.com/NVIDIA/TileGym) | `skill` | `cross-platform` | `methodology`, `agent-skill` | 提出 Think First, Query Second, Measure Everything 原则，防止 Agent 脱离 Profiling 机械套用清单。 |


---

## 前沿学术论文（核心 AI 负载与 LLM-for-Kernel）

> 聚焦 Attention/MLA、MoE 通算重叠、低比特量化与 LLM/RL 自动化算子生成的顶层高权重论文，已剔除传统 HPC 科学计算与重复综述。（数据源：[`data/papers.yaml`](data/papers.yaml)）

| 权重 | 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |
| :---: | :--- | :---: | :--- | :--- | :--- |
| **S** | [FlashAttention-3: Fast and Accurate Attention with Asynchrony and Low-precision](https://arxiv.org/abs/2407.08608) | `paper` | `cross-platform` | `attention`, `async-pipeline`, `fp8` | 异步流水掩盖与 FP8 低精度 Attention 的奠基性论文，其流水重叠与量化误差抑制思想可直接迁移至 Ascend C。 |
| **S** | [DeepSeek-V3 Technical Report（MLA / 细粒度 FP8 / DualPipe 通算重叠）](https://arxiv.org/abs/2412.19437) | `paper` | `cross-platform` | `mla`, `fp8`, `moe`, `comm-overlap` | 定义当代大模型算子三大核心战场：MLA 压缩注意力、细粒度 FP8 矩阵乘与 MoE 双流水通算重叠。 |
| **S** | [W4A16 Mixed-Precision Matrix Multiplication on Decoupled Architecture: Kernel Design and Memory Bottleneck Analysis for Ascend NPUs](https://arxiv.org/abs/2601.16536) | `paper` | `910B`, `Atlas-A2` | `gemm`, `quantization`, `memory-bottleneck` | 针对 AIC/AIV 分离架构剖析 W4A16 混合精度矩阵乘的访存瓶颈，给出反量化与 Cube 协同的高效 Kernel 设计。 |
| **S** | [KernelBench: Can LLMs Write Efficient GPU Kernels?](https://arxiv.org/abs/2502.10517) | `paper` | `cross-platform` | `llm-for-kernels`, `benchmark` | AI 写 Kernel 领域的行业基准（fast_p 指标与分级评测），确立正确性与硬件加速比联合打分范式。 |
| **S** | [MultiKernelBench: A Multi-Platform Benchmark for Kernel Generation](https://arxiv.org/abs/2507.17773) | `paper` | `910B`, `cross-platform` | `llm-for-kernels`, `benchmark`, `ascend-c` | 首个横跨 CUDA / Ascend C / Pallas TPU 的多硬件算子生成基准，揭示跨平台语料稀疏与少样本提示规律。 |
| **S** | [Kevin: Multi-Turn RL for Generating CUDA Kernels](https://arxiv.org/abs/2507.11948) | `paper` | `cross-platform` | `llm-for-kernels`, `rl`, `anti-hacking` | 多轮强化学习迭代调优 Kernel 的代表作，系统解决代理静默回退 PyTorch 与 Reward Hacking 作弊问题。 |
| **S** | [AscendOptimizer: Episodic Agent for Ascend NPU Operator Optimization](https://arxiv.org/abs/2603.23566) | `paper` | `910B` | `llm-for-kernels`, `agent`, `tiling` | 面向已有算子的自动化调优 Agent，结合 Profiling 闭环搜索 Host Tiling、Rewind 消融归因并沉淀情景经验卡。 |
| **S** | [AgenticCANN: Automated Ascend C Operator Generation via Knowledge-Augmented Agentic Evolution](https://arxiv.org/abs/2607.26661) | `paper` | `910B` | `llm-for-kernels`, `agent`, `ascend-c` | 采用分层领域知识路由与阶段自适应演化策略，弥补低语料环境下大模型生成 Ascend C 算子的能力缺口。 |
| **S** | [CANN Bench: Benchmarking Ascend NPU Operator Generation and Verification](https://arxiv.org/abs/2607.20518) | `paper` | `910B` | `benchmark`, `verification`, `ascend-c` | 建立编译通过率、全用例精度与硬件真实加速比三维评测基准，严厉拦截偷调高层 API 或单 Shape 硬编码。 |
| A | [Serving Large Language Models on Huawei CloudMatrix384](https://arxiv.org/abs/2506.12708) | `paper` | `910B`, `910C` | `architecture`, `llm-serving`, `cluster` | 系统性介绍华为 CloudMatrix384 超节点架构、多 Die 互联带宽特性及大模型推理通信/算子协同优化。 |
| A | [AscendKernelGen: A Systematic Study of LLM-Based Kernel Generation for Neural Processing Units](https://arxiv.org/abs/2601.07160) | `paper` | `910B` | `llm-for-kernels`, `benchmark`, `ascend-c` | 提出 Ascend-CoT 数据集、KernelGen-LM 与 NPUKernelBench，系统研究大模型生成昇腾 Kernel 的 SFT/RL 路径。 |
| A | [AscendCraft: Automatic Ascend NPU Kernel Generation via DSL-Guided Transcompilation](https://arxiv.org/abs/2601.22760) | `paper` | `910B` | `llm-for-kernels`, `dsl`, `compiler` | 通过轻量级抽象 DSL 对片上执行语义建模并转译降维至 Ascend C，绕过 LLM 直接手写底层语法的高失败率。 |
| A | [AscendGYM: Cost-Aware Kernel Optimization Benchmark for Ascend NPUs](https://arxiv.org/abs/2611.17621) | `paper` | `910B` | `benchmark`, `llm-for-kernels`, `cost-aware` | 引入 Speedup-Token Score（STS）指标，衡量 Agent 以最少搜索与编译成本换取真实硬件加速比的效率。 |


---

## PPT 讲义、分享视频与深度博客

> 以网址形式收录高含金量的达芬奇微架构（Cube/Vector/MTE/UB Bank Conflict/L2 Swizzle）大会 PPT、视频与实战博客，拒绝大体积二进制文件入库。（数据源：[`data/ppts_and_talks.yaml`](data/ppts_and_talks.yaml)）

暂无条目。可直接编辑 [`data/ppts_and_talks.yaml`](data/ppts_and_talks.yaml) 并按文件内模板添加高价值 PPT / 视频 / 博客网址。
