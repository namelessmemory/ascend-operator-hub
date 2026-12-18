# Ascend Operator Hub（昇腾算子知识库）

> **以结构化网址为核心的昇腾（Ascend NPU）算子知识与调优资源导航**：不直接存放大体积 PDF / PPT 二进制文件，所有文档、论文、PPT 与 Agent Skill 均以轻量化 YAML 索引维护，支持人机共读与自动化死链巡检。

当前已收录 **28** 条已核验链接（覆盖 **5** 个专题分类）。新增或补充链接（包括大会 PPT、视频、博客）请查看 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 目录导航

1. **官方技术文档与 Profiling 工具链**（`6` 条）— 数据源：[`data/docs_and_tools.yaml`](data/docs_and_tools.yaml)
2. **Agent Skills 与算子调优方法论**（`5` 条）— 数据源：[`data/skills.yaml`](data/skills.yaml)
3. **前沿学术论文（架构、算子与 Agent 调优）**（`11` 条）— 数据源：[`data/papers.yaml`](data/papers.yaml)
4. **多 DSL 生态与开源实战案例**（`6` 条）— 数据源：[`data/dsl_and_cases.yaml`](data/dsl_and_cases.yaml)
5. **PPT 讲义、分享视频与实战博客**（`0` 条）— 数据源：[`data/ppts_and_talks.yaml`](data/ppts_and_talks.yaml)

---

## 资源结构约定

- **唯一数据源**：`data/*.yaml`（`README.md` 由 `python scripts/build_readme.py` 自动生成，请勿手工修改本文件表格）。
- **防失效机制**：建议为易失效的 PPT / 博客补充 `archive_url`（如 Wayback Machine 快照）；`templates/workflows/` 下已预置每周自动死链检查与 README 同步校验模板。
- **AI Agent 友好**：每条记录均标注 `type`、`topics`、`soc` 与 `tldr`，Agent 可先读取轻量 YAML 定位所需资料再按需访问外链。

---

## 官方技术文档与 Profiling 工具链

> 华为昇腾 CANN、Ascend C 官方文档入口及 msprof / msOpProf / msPTI 等官方性能采集与分析工具链网址。（数据源：[`data/docs_and_tools.yaml`](data/docs_and_tools.yaml)）

| 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |
| :--- | :---: | :--- | :--- | :--- |
| [华为昇腾官方文档中心（CANN / Ascend C / MindStudio / msProf）](https://www.hiascend.com/document) | `doc` | `910A`, `910B`, `Atlas-A2`, `Atlas-A3`, `310P` | `cann`, `ascend-c`, `msprof` | [CANN 7.0+] 昇腾全栈官方文档总入口，包含 CANN 编程指南、Ascend C 算子开发与 MindStudio/msProf 性能调优手册。 |
| [Ascend/msprof（性能数据采集工具与文档）](https://github.com/Ascend/msprof) | `tool` | `generic` | `msprof`, `profiling` | 昇腾官方命令行性能数据采集工具仓，用于抓取 CANN 层与 NPU 硬件执行耗时、流水线及带宽指标。 |
| [Ascend/msprof-analyze（自动化性能分析、对比与专家诊断 Advisor）](https://github.com/Ascend/msprof-analyze) | `tool` | `generic` | `msprof`, `profiling`, `advisor` | 官方 Profiling 自动化分析工具，提供性能统计对比、专家诊断 Advisor 与集群通信分析能力。 |
| [Ascend/msopprof（msOpProf 单算子级性能分析与仿真流水工具）](https://github.com/Ascend/msopprof) | `tool` | `910B`, `Atlas-A2`, `Atlas-A3` | `msprof`, `op-profiling`, `simulator` | 单算子级精细化性能剖析与仿真流水分析工具，覆盖实机采集与 Simulator 指令级流水诊断。 |
| [Ascend/mspti（MindStudio Profiling Tools Interface 底层采集 API）](https://github.com/Ascend/mspti) | `doc` | `generic` | `msprof`, `profiling`, `api` | MindStudio 提供的 C/Python 底层 Profiling 接口库，支持自定义性能打点与细粒度采集工具开发。 |
| [Ascend/samples（官方 CANN / AscendCL / Ascend C 算子样例库）](https://github.com/Ascend/samples) | `repo` | `generic` | `ascend-c`, `samples`, `cann` | 华为昇腾官方样例总仓，收录 AscendCL 应用、Ascend C 自定义算子工程模板、构建与测试脚本。 |

---

## Agent Skills 与算子调优方法论

> 面向 Coding Agent 的昇腾算子开发/调优 Skill 仓库，以及跨硬件可迁移的 Kernel 优化方法论。（数据源：[`data/skills.yaml`](data/skills.yaml)）

| 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |
| :--- | :---: | :--- | :--- | :--- |
| [Ascend/agent-skills（华为昇腾官方 Agent Skills 套件）](https://github.com/Ascend/agent-skills) | `skill` | `910B`, `Atlas-A2`, `Atlas-A3` | `agent-skill`, `ascend-c`, `profiling`, `precision` | 覆盖 Ascend C 性能/精度/msSanitizer 排查、CATLASS、Triton-Ascend 与 Profiling 异常归因的官方 Skill 集。 |
| [DAGroup-PKU/ResearchBoost-Agent（北京大学 Ascend C 调优 Skill）](https://github.com/DAGroup-PKU/ResearchBoost-Agent) | `skill` | `Atlas-A2`, `Atlas-A3` | `agent-skill`, `ascend-c`, `pipeline` | 提出 4 层流水分析模型、零仿真重叠因子（Overlap Factor）及 Atlas A2/A3 与 A5 代际硬隔离方法。 |
| [KernelHive/ascendc-skill（社区 Ascend C 算子开发与调优 Skill 仓库）](https://github.com/KernelHive/ascendc-skill) | `skill` | `910B`, `Atlas-A2` | `agent-skill`, `ascend-c` | 社区维护的 Ascend C 算子开发与性能优化 Agent Skill 模板集合。 |
| [mit-han-lab/KernelWiki（MIT HAN Lab 跨平台 Kernel 调优知识库）](https://github.com/mit-han-lab/KernelWiki) | `skill` | `generic` | `methodology`, `kernel-opt` | 强调实证主义调优准则：一切历史经验仅作先验线索，标明硬件/版本边界，冲突时以目标机实测为准。 |
| [NVIDIA/TileGym（Question-Gated 检索与实测优先调优方法论）](https://github.com/NVIDIA/TileGym) | `skill` | `generic` | `methodology`, `agent-skill` | 提出 Think First, Query Second, Measure Everything 原则，防止 Agent 脱离 Profiling 机械套用清单。 |

---

## 前沿学术论文（架构、算子与 Agent 调优）

> 聚焦昇腾达芬奇架构评测、高精度/量化矩阵乘 Kernel 设计，以及 LLM/Agent 自动化算子生成的 arXiv 论文索引。（数据源：[`data/papers.yaml`](data/papers.yaml)）

| 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |
| :--- | :---: | :--- | :--- | :--- |
| [Parallel Scan on Ascend AI Accelerators](https://arxiv.org/abs/2505.15112) | `paper` | `910B` | `architecture`, `ascend-c`, `parallel-scan` | 剖析 910B 上 2:1 的 AIV/AIC 分离布局、MTE 搬运引擎与 UB 约束，并给出并行前缀和高效实现。 |
| [SGEMM-cube: Precision-Recovery FP32 GEMM Approximation on Ascend NPUs with FP16 Matrix Engines](https://arxiv.org/abs/2507.23387) | `paper` | `910B` | `architecture`, `gemm`, `cube`, `precision` | 利用昇腾 FP16 Cube 矩阵引擎实现高精度恢复的 FP32 SGEMM 近似方案，并分析软件显式管理片上存储的访存瓶颈。 |
| [Serving Large Language Models on Huawei CloudMatrix384](https://arxiv.org/abs/2506.12708) | `paper` | `910B`, `910C` | `architecture`, `llm-serving`, `cluster` | 系统性介绍华为 CloudMatrix384 超节点架构、多 Die 互联带宽特性及大模型推理算子与服务优化。 |
| [Huawei Cloud Model-as-a-Service on the CloudMatrix384 SuperPod](https://arxiv.org/abs/2508.02520) | `paper` | `910C` | `architecture`, `llm-serving`, `superpod` | 进一步阐述 CloudMatrix384 SuperPod 在 MaaS 场景下的通信拓扑、算子协同与推理吞吐优化。 |
| [W4A16 Mixed-Precision Matrix Multiplication on Decoupled Architecture: Kernel Design and Memory Bottleneck Analysis for Ascend NPUs](https://arxiv.org/abs/2601.16536) | `paper` | `910B`, `Atlas-A2` | `gemm`, `quantization`, `memory-bottleneck` | 针对 AIC/AIV 分离架构分析 W4A16 混合精度矩阵乘的访存瓶颈，给出反量化与 Cube 协同的 Kernel 设计。 |
| [AscendKernelGen: A Systematic Study of LLM-Based Kernel Generation for Neural Processing Units](https://arxiv.org/abs/2601.07160) | `paper` | `910B` | `llm-for-kernels`, `benchmark`, `ascend-c` | 提出 Ascend-CoT 数据集、KernelGen-LM 模型与 NPUKernelBench 基准，系统研究大模型生成昇腾 Kernel 的瓶颈与强化学习方法。 |
| [AscendCraft: Automatic Ascend NPU Kernel Generation via DSL-Guided Transcompilation](https://arxiv.org/abs/2601.22760) | `paper` | `910B` | `llm-for-kernels`, `dsl`, `compiler` | 通过轻量级抽象 DSL 对片上执行语义建模并转译降维至 Ascend C，绕过 LLM 直接手写复杂 Ascend C 语法的高失败率。 |
| [AscendOptimizer: Episodic Agent for Ascend NPU Operator Optimization](https://arxiv.org/abs/2603.23566) | `paper` | `910B` | `llm-for-kernels`, `agent`, `tiling` | 面向已有算子的自动化调优 Agent，结合 Profiling 闭环搜索 Host Tiling、Rewind 消融归因并沉淀情景经验卡。 |
| [CANN Bench: Benchmarking Ascend NPU Operator Generation and Verification](https://arxiv.org/abs/2607.20518) | `paper` | `910B` | `benchmark`, `verification`, `ascend-c` | 建立编译通过率、全用例精度与硬件真实加速比三维评测基准，强调拦截偷调高层 API 或单 Shape 硬编码等作弊行为。 |
| [AgenticCANN: Automated Ascend C Operator Generation via Knowledge-Augmented Agentic Evolution](https://arxiv.org/abs/2607.26661) | `paper` | `910B` | `llm-for-kernels`, `agent`, `ascend-c` | 采用分层领域知识路由与阶段自适应演化策略，弥补低语料环境下大模型生成 Ascend C 算子的能力缺口。 |
| [AscendGYM: Cost-Aware Kernel Optimization Benchmark for Ascend NPUs](https://arxiv.org/abs/2611.17621) | `paper` | `910B` | `benchmark`, `llm-for-kernels`, `cost-aware` | 引入 Speedup-Token Score（STS）指标，衡量 Agent 以最少搜索与编译成本换取真实硬件加速比的效率。 |

---

## 多 DSL 生态与开源实战案例

> Triton-Ascend、TileLang-Ascend 等多前端编译器生态，以及社区高参考价值的 Ascend C 优化案例仓库。（数据源：[`data/dsl_and_cases.yaml`](data/dsl_and_cases.yaml)）

| 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |
| :--- | :---: | :--- | :--- | :--- |
| [Ascend/triton-ascend（官方 Triton-Ascend 编译器与昇腾后端适配）](https://github.com/Ascend/triton-ascend) | `repo` | `910B`, `Atlas-A2` | `triton`, `dsl`, `compiler` | 华为昇腾官方 Triton 编译器适配仓库，将 Python Triton Block 编程模型编译降维至昇腾 NPU 执行。 |
| [Ascend/triton-ascend-ops（官方 Triton-Ascend 算子库与调优样例）](https://github.com/Ascend/triton-ascend-ops) | `repo` | `910B`, `Atlas-A2` | `triton`, `ops`, `samples` | 官方 Triton-Ascend 算子实现集合与最佳调优实践（含 UB 容量约束、对角线 Grid 调度与双缓冲示例）。 |
| [tile-ai/tilelang（TileLang 高性能算子 DSL 主仓）](https://github.com/tile-ai/tilelang) | `repo` | `generic` | `tilelang`, `dsl`, `compiler` | 基于 TVM 构建的高性能算子编程 DSL 主仓库，提供统一张量切分、显式流水与多硬件后端支持。 |
| [tile-ai/tilelang-ascend（TileLang 昇腾后端集成层）](https://github.com/tile-ai/tilelang-ascend) | `repo` | `910B`, `Atlas-A2` | `tilelang`, `dsl`, `gemm`, `attention` | 将 TileLang 原语映射至昇腾 Cube/Vector 单元与片上缓存流水线的集成后端，覆盖 GEMM、Vector 与 FlashAttention。 |
| [HyosungSink/CANN-AscendC-optimization-Cases（67 个 CANN 9.0+ 优化案例）](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases) | `repo` | `Atlas-A2`, `Atlas-A3` | `ascend-c`, `cases`, `optimization` | [CANN 9.0+] 收录 67 个面向 Atlas A2/A3 的 Ascend C 算子源码与多轮实测优化记录，适合对照学习常见算子切分套路。 |
| [deepseek-ai/DeepGEMM-Ascend（昇腾 NPU 高效矩阵乘参考实现）](https://github.com/deepseek-ai/DeepGEMM-Ascend) | `repo` | `910B`, `Atlas-A2` | `gemm`, `ascend-c`, `optimization` | DeepSeek 开源的昇腾 NPU 高效矩阵乘 Kernel 参考实现，重点展示大矩阵切分与片上流水编排技巧。 |

---

## PPT 讲义、分享视频与实战博客

> 用于以网址形式收录大会 PPT、内部分享讲义、视频回放及深度技术博客（避免将大体积二进制文件直接提交进仓库）。（数据源：[`data/ppts_and_talks.yaml`](data/ppts_and_talks.yaml)）

暂无条目。可直接编辑 [`data/ppts_and_talks.yaml`](data/ppts_and_talks.yaml) 并按文件内模板添加 PPT / 分享视频 / 博客网址。
