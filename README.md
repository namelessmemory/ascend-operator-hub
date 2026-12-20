# Ascend Operator Hub（V3：Agent-Native 昇腾 AI 算子开发全能知识库）

> **Agent-Native + 高信噪比 + 硬件代际硬隔离**：不存放大体积 PDF / PPT 二进制文件，结合离线本地知识层（`SKILL.md` / `knowledge/` / `scripts/query_hub.py`）与结构化前沿链接库（`data/*.yaml`），支撑 AI Agent 与工程师完成从算子设计、编码、排障到 Profiling 调优的完整闭环。

当前共收录 **53** 条已核验链接（**Tier S 必读核心：38** ｜ **Tier A 重要参考：15**），覆盖 **5** 个专题。新增/剔除准则与硬件隔离规范见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## Agent 快速入口（本地离线知识 + 检索 CLI）

- **Agent 技能总入口**：[`SKILL.md`](SKILL.md)（三条铁律、技术栈决策树、防 Reward Hacking 检查表）
- **仓库引导文件**：[`AGENTS.md`](AGENTS.md)（Agent 启动与维护命令速查）
- **本地离线微架构与排障手册**：
  - [`knowledge/hardware_specs.md`](knowledge/hardware_specs.md) — AIC/AIV 分离架构、910B 片上存储预算与 A2 / A3 / A5 代际硬隔离矩阵
  - [`knowledge/msopprof_diagnosis.md`](knowledge/msopprof_diagnosis.md) — `msprobe` / `mssanitizer` / `msopprof` / `msprof-analyze` 瓶颈归因诊断矩阵
  - [`knowledge/ascendc_pitfalls.md`](knowledge/ascendc_pitfalls.md) — 32B 对齐、双缓冲 UB 减半、ND/NZ 布局、同步死锁与 FP32 累加防坑清单
- **确定性检索 CLI（零第三方依赖）**：`python scripts/query_hub.py --soc Atlas-A2 --topic mla --tier S --json`

## 收录铁律与硬件隔离标签规范

- **只留高权重**：优先覆盖 Attention / MLA / NSA、GEMM / Grouped GEMM、MoE 通算重叠（MC2 / DeepEP）、FP8 / FP4 / W4A16 低比特量化、CATLASS / PTO-ISA / AscendNPU-IR / Triton-Ascend / TileLang / SGLang-NPU / FlagGems、`msprof` / `msopprof` / `msSanitizer` / `msProbe`，以及高权威 LLM-for-Kernel 方法论与官方 Agent Skill。
- **硬件代际与跨平台硬隔离标签（`soc`）**：
  - 昇腾硬件：`910B`、`Atlas-A2`、`Atlas-A3`、`Ascend-950`、`Atlas-A5`（严禁将 `Atlas-A5` / `CANN 9.3+` 专属特性照搬至 `910B` / `Atlas-A2`）
  - 非昇腾参照：`nvidia-gpu` + `methodology-ref`（仅算法/架构参照）或 `methodology-only`（仅代理工作流方法论参照）
  - 通用标签：`cross-platform`（跨硬件理论/标准）、`generic`（与具体 SoC 无关的通用工具）
- **坚决做减法**：拒绝传统 HPC 科学计算、底层 Profiler 二次开发接口、已废弃/停更镜像与高度重复早期基准；每条资源必须标明 `tier: S | A`。
- **人机共读 + 防失效**：`data/*.yaml` 为唯一数据源（`README.md` 由 `scripts/build_readme.py` 自动生成并校验重复 URL），易失效外链请补充 `archive_url` 快照。

## 目录导航

1. **官方技术文档、Profiling 与排障工具链**（`9` 条：S=`8` / A=`1`）— 数据源：[`data/docs_and_tools.yaml`](data/docs_and_tools.yaml)
2. **生产级核心算子库、模板引擎与多前端 DSL**（`20` 条：S=`14` / A=`6`）— 数据源：[`data/core_ops_and_dsl.yaml`](data/core_ops_and_dsl.yaml)
3. **Agent Skills 与算子调优方法论**（`5` 条：S=`3` / A=`2`）— 数据源：[`data/skills.yaml`](data/skills.yaml)
4. **前沿学术论文（核心 AI 负载与 LLM-for-Kernel）**（`14` 条：S=`10` / A=`4`）— 数据源：[`data/papers.yaml`](data/papers.yaml)
5. **PPT 讲义、分享视频与深度博客**（`5` 条：S=`3` / A=`2`）— 数据源：[`data/ppts_and_talks.yaml`](data/ppts_and_talks.yaml)

---

## 官方技术文档、Profiling 与排障工具链

> 聚焦昇腾算子官方文档、性能剖析（msprof/msOpProf）、内存与同步安全检查（msSanitizer）及精度定位（msProbe）核心工具链。（数据源：[`data/docs_and_tools.yaml`](data/docs_and_tools.yaml)）

| 权重 | 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |
| :---: | :--- | :---: | :--- | :--- | :--- |
| **S** | [华为昇腾官方文档中心（CANN / Ascend C / MindStudio / msProf）](https://www.hiascend.com/document) | `doc` | `910B`, `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `cann`, `ascend-c`, `msprof` | [CANN 8.0+ / 9.0+] 昇腾全栈官方文档 Web 门户入口（动态渲染）；Agent 检索建议优先搭配本地 knowledge/*.md 与下方 ReadTheDocs 静态文档。 |
| **S** | [Triton-Ascend 官方文档（ReadTheDocs）](https://triton-ascend.readthedocs.io/en/latest/) | `doc` | `910B`, `Atlas-A2`, `Atlas-A3` | `triton`, `dsl`, `docs` | Triton-Ascend 官方在线文档，包含安装、NPU 编程约束、Grid/UB 调优指南与 API 参考，比动态门户更便于 Agent 检索。 |
| **S** | [vLLM-Ascend 官方开发者文档（ReadTheDocs）](https://vllm-ascend.readthedocs.io/en/latest/) | `doc` | `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `llm-serving`, `docs`, `optimization` | vLLM-Ascend 官方技术文档，涵盖硬件代际支持矩阵、自定义算子接入、图模式与推理性能调优指南。 |
| **S** | [Ascend/msprof（性能数据采集工具）](https://github.com/Ascend/msprof) | `tool` | `generic` | `msprof`, `profiling` | 官方命令行性能采集工具仓，抓取 CANN 层与 NPU 硬件执行耗时、流水线占比及 HBM 带宽指标。 |
| **S** | [Ascend/msopprof（msOpProf 单算子实机与仿真流水分析）](https://github.com/Ascend/msopprof) | `tool` | `910B`, `Atlas-A2`, `Atlas-A3` | `msprof`, `op-profiling`, `simulator` | 单算子级精细化剖析与仿真工具，支持实机硬件指标采集与 Simulator 指令级流水瓶颈定位。 |
| **S** | [Ascend/msprof-analyze（自动化性能对比与专家诊断 Advisor）](https://github.com/Ascend/msprof-analyze) | `tool` | `generic` | `msprof`, `profiling`, `advisor` | 官方 Profiling 自动化分析工具，提供性能基线对比、专家诊断 Advisor 与多卡通信瓶颈汇总。 |
| **S** | [Ascend/mssanitizer（Ascend C 内存越界/竞态/死锁检查工具）](https://gitcode.com/Ascend/mssanitizer) | `tool` | `910B`, `Atlas-A2`, `Atlas-A3` | `sanitizer`, `debugging`, `ascend-c` | MindStudio Sanitizer 算子异常检测工具，用于定位 UB/GM 越界、数据竞态与核间同步死锁。 |
| **S** | [Ascend/msprobe（MindStudio Probe 全场景精度比对定位工具）](https://github.com/Ascend/msprobe) | `tool` | `910B`, `Atlas-A2`, `Atlas-A3` | `precision`, `debugging`, `llm-serving` | 全场景精度调试工具链，支持单算子与 vLLM/SGLang 推理场景的 Tensor/KV Cache Dump 与精度漂移定位。 |
| A | [TileLang 官方文档与主页](https://tilelang.com/) | `doc` | `cross-platform` | `tilelang`, `dsl`, `docs` | TileLang 官方文档门户，系统讲解 Tile 级显式流水、内存层次抽象与多后端（含昇腾）编程模型。 |


---

## 生产级核心算子库、模板引擎与多前端 DSL

> 大模型训练/推理一线生产算子源码（CATLASS / ops-transformer / ops-nn / vLLM-Ascend / sgl-kernel-npu / FlagGems）、统一编译底座（PTO-ISA / AscendNPU-IR）、跨硬件标杆及 Triton/TileLang 多前端生态。（数据源：[`data/core_ops_and_dsl.yaml`](data/core_ops_and_dsl.yaml)）

| 权重 | 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |
| :---: | :--- | :---: | :--- | :--- | :--- |
| **S** | [cann/catlass（昇腾版 CUTLASS 底层矩阵与融合模板库）](https://gitcode.com/cann/catlass) | `repo` | `Atlas-A2`, `Atlas-A3` | `catlass`, `gemm`, `fusion`, `attention` | CANN 官方线性代数模板库，白盒化控制 GM/L1/L0 数据搬运与 TileShape，覆盖 Cube/Vector 融合、HiFloat8 与 Flash-MLA。 |
| **S** | [cann/ops-transformer（官方大模型生产算子源码）](https://gitcode.com/cann/ops-transformer) | `repo` | `Atlas-A2`, `Atlas-A3` | `attention`, `moe`, `ascend-c`, `llm` | CANN 开源 Transformer 核心算子库，收录 FlashAttention 变体、MegaMoE 等生产级大模型融合算子实现。 |
| **S** | [cann/ops-nn（官方神经网络与低比特量化算子库）](https://gitcode.com/cann/ops-nn) | `repo` | `Atlas-A2`, `Atlas-A3` | `quantization`, `fp8`, `fp4`, `ascend-c` | CANN 开源基础神经网络算子库，包含动态低比特量化与 FP8 / MXFP8 / MXFP4 融合算子及 JIT 扩展。 |
| **S** | [cann/pto-isa（昇腾并行 Tile 虚拟指令集 PTO-ISA）](https://gitcode.com/cann/pto-isa) | `repo` | `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `pto-isa`, `tile`, `dsl`, `compiler` | [CANN 9.0+] CANN 官方 Parallel Tile Operation 虚拟指令集（90+ Tile 指令），是 PyPTO 与 TileLang 跨昇腾硬件代际统一降维的核心底座。 |
| **S** | [Ascend/AscendNPU-IR（BiSheng MLIR 开放编译器中间表示）](https://gitcode.com/Ascend/ascendnpu-ir)（[快照](https://github.com/Ascend/AscendNPU-IR)） | `repo` | `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `compiler`, `mlir`, `bisheng`, `ir` | [CANN 9.0+] 基于 MLIR 的昇腾开放编译器 IR（BiSheng IR），桥接 Triton/TileLang/PyPTO 等多前端 DSL 与底层昇腾指令生成。 |
| **S** | [vllm-project/vllm-ascend（工业界推理生产算子插件）](https://github.com/vllm-project/vllm-ascend) | `repo` | `Atlas-A2`, `Atlas-A3` | `llm-serving`, `mla`, `moe`, `mc2`, `quantization` | vLLM 官方昇腾后端插件，集中了 PagedAttention、MLA、MoE 通算掩盖（MC2）与 W4A8/MXFP4 推理融合实践。 |
| **S** | [sgl-project/sgl-kernel-npu（SGLang 昇腾生产级推理算子库）](https://github.com/sgl-project/sgl-kernel-npu) | `repo` | `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `llm-serving`, `ascend-c`, `triton`, `tilelang`, `moe` | SGLang 官方昇腾 NPU Kernel 库，采用 Ascend C AOT 与 Triton/TileLang JIT 混合算子注册机制，覆盖 MLA/MoE/MTP 等前沿推理核。 |
| **S** | [FlagOpen/FlagGems（跨硬件 Triton 大模型算子库，原生适配昇腾）](https://github.com/FlagOpen/FlagGems) | `repo` | `910B`, `Atlas-A2`, `Atlas-A3`, `cross-platform` | `triton`, `ops`, `llm`, `quantization` | 基于 Triton 实现的高性能大模型通用算子库，通过多级算子路由原生适配昇腾，覆盖 Gated RMSNorm、RoPE、MoE 路由与量化原语。 |
| **S** | [deepseek-ai/DeepGEMM-Ascend（昇腾 Ascend 950 / A5 极致矩阵乘库）](https://github.com/deepseek-ai/DeepGEMM-Ascend) | `repo` | `Ascend-950`, `Atlas-A5` | `gemm`, `ascend-c`, `optimization`, `fp8`, `fp4` | [CANN 9.3+] DeepSeek 开源的昇腾 Ascend 950（Atlas A5）极致矩阵乘库，支持 BF16/FP8/FP4 GEMM、MQA logits 与 MegaMoE，采用稀疏数据加载与协程流水线（硬隔离：不可直接照搬至 910B/A2）。 |
| **S** | [triton-lang/triton-ascend（官方 Triton-Ascend 上游主仓）](https://github.com/triton-lang/triton-ascend) | `repo` | `910B`, `Atlas-A2`, `Atlas-A3` | `triton`, `dsl`, `compiler` | 原 Ascend/triton-ascend 已迁入 Triton 上游官方组织并持续活跃更新，将 Python Triton Block 模型编译降维至昇腾 NPU。 |
| **S** | [tile-ai/tilelang-ascend（TileLang 昇腾后端集成层）](https://github.com/tile-ai/tilelang-ascend) | `repo` | `910B`, `Atlas-A2` | `tilelang`, `dsl`, `gemm`, `attention` | 将 TileLang 原语映射至昇腾 Cube/Vector 单元与片上缓存流水线，覆盖 GEMM、Vector 与 FlashAttention。 |
| **S** | [NVIDIA/cutlass（CUTLASS 与 CuTe DSL 底层模板标杆）](https://github.com/NVIDIA/cutlass) | `repo` | `nvidia-gpu`, `methodology-ref` | `gemm`, `dsl`, `cute`, `benchmark` | 高性能线性代数模板库及 Python 嵌入式 CuTe DSL 行业标杆，理解现代 Tile/Layout 抽象与昇腾 CATLASS 设计理念的必读参照。 |
| **S** | [deepseek-ai/FlashMLA（MLA 融合 Attention Kernel 行业标杆）](https://github.com/deepseek-ai/FlashMLA) | `repo` | `nvidia-gpu`, `methodology-ref` | `mla`, `attention`, `benchmark` | Multi-head Latent Attention 极致优化内核标杆实现（CUDA/PTX 实现，仅作算法与 KV 压缩访存模式跨硬件参照，不可直接编译于昇腾）。 |
| **S** | [deepseek-ai/DeepEP（MoE Expert Parallelism 通算协同标杆）](https://github.com/deepseek-ai/DeepEP) | `repo` | `nvidia-gpu`, `methodology-ref` | `moe`, `comm-overlap`, `benchmark` | MoE 专家并行低延迟/高吞吐通信库标杆（NVIDIA 实现，仅作设计昇腾 MC2 与通算重叠 Kernel 的算法参照）。 |
| A | [Ascend/pytorch（TorchNPU 昇腾 PyTorch 适配主仓）](https://github.com/Ascend/pytorch) | `repo` | `910B`, `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `pytorch`, `torch-npu`, `integration` | 昇腾 PyTorch 官方适配插件主仓，自定义 Ascend C/Triton 算子接入 PyTorch 运行时、图编译与流管理必查。 |
| A | [Ascend/op-plugin（TorchNPU 官方算子注册与调度插件仓）](https://github.com/Ascend/op-plugin) | `repo` | `910B`, `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `pytorch`, `op-plugin`, `aclnn`, `ascend-c` | 查看 PyTorch ATen 算子到 aclnn / Ascend C 算子的官方绑定、Shape 推导与分发实现范式。 |
| A | [HyosungSink/CANN-AscendC-optimization-Cases（67 个 CANN 9.0+ 优化案例）](https://github.com/HyosungSink/CANN-AscendC-optimization-Cases) | `repo` | `Atlas-A2`, `Atlas-A3` | `ascend-c`, `cases`, `optimization` | [CANN 9.0+] 社区个人整理的 67 个 Atlas A2/A3 Ascend C 算子源码与实测优化记录（注意：60-66 号 tcuscan 案例为传统 HPC 算子，AI 场景请聚焦前 59 个与 67 号案例）。 |
| A | [Ascend/triton-ascend-ops（官方 Triton-Ascend 算子样例与调优实践）](https://github.com/Ascend/triton-ascend-ops) | `repo` | `910B`, `Atlas-A2` | `triton`, `ops`, `samples` | 官方 Triton-Ascend 算子实现集合与最佳调优实践（含 UB 容量约束、对角线 Grid 调度与双缓冲示例）。 |
| A | [tile-ai/tilelang（TileLang 高性能算子 DSL 主仓）](https://github.com/tile-ai/tilelang) | `repo` | `cross-platform` | `tilelang`, `dsl`, `compiler` | 基于 TVM 构建的高性能算子编程 DSL 主仓库，提供统一张量切分、显式流水与多硬件后端基础设施。 |
| A | [flashinfer-ai/flashinfer（工业界 LLM Serving Attention 与采样核标杆）](https://github.com/flashinfer-ai/flashinfer) | `repo` | `nvidia-gpu`, `methodology-ref` | `attention`, `llm-serving`, `paged-attention`, `benchmark` | 大模型推理 Attention/Paged KV Cache/变长批处理与采样内核行业标杆，跨硬件借鉴推理调度与融合设计。 |


---

## Agent Skills 与算子调优方法论

> 精选高信噪比昇腾官方/高校 Agent Skills，以及经实证检验的跨平台 Kernel 优化方法论（已严格隔离硬件边界）。（数据源：[`data/skills.yaml`](data/skills.yaml)）

| 权重 | 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |
| :---: | :--- | :---: | :--- | :--- | :--- |
| **S** | [Ascend/agent-skills（华为昇腾官方 Agent Skills GitCode 主仓）](https://gitcode.com/ascend/agent-skills)（[快照](https://github.com/Ascend/agent-skills)） | `skill` | `910B`, `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `agent-skill`, `ascend-c`, `profiling`, `precision` | 昇腾官方 Agent Skills 主仓（GitHub 镜像更新滞后）。算子开发请聚焦 skills/ 下的 ascendc-operator-*、catlass-operator-*、triton-operator-*、tilelang-* 与 ascend-profiling-anomaly，忽略无关运维/K8s Skill。 |
| **S** | [cann/cannbot-skills（CANN 社区官方 CANNBot Agent 技能套件）](https://gitcode.com/cann/cannbot-skills) | `skill` | `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `agent-skill`, `ascend-c`, `pto-isa`, `tilelang`, `triton` | [CANN 9.0+] CANN 官方 Agent 基础设施 CANNBot 的技能仓，覆盖 Ascend C、PyPTO、TileLang、Triton 算子生成、排障与调优标准化工作流。 |
| **S** | [DAGroup-PKU/ResearchBoost-Agent（北京大学 Ascend C 调优 Skill：ascend-opt）](https://github.com/DAGroup-PKU/ResearchBoost-Agent/tree/ascend/skills/ascend-opt)（[快照](https://github.com/DAGroup-PKU/ResearchBoost-Agent)） | `skill` | `Atlas-A2`, `Atlas-A3` | `agent-skill`, `ascend-c`, `pipeline` | 直链 ascend 分支核心算子优化 Skill，提出 4 层流水分析模型、零仿真重叠因子（Overlap Factor）及 Atlas A2/A3 与 A5 代际硬隔离方法。 |
| A | [mit-han-lab/KernelWiki（NVIDIA Blackwell/Hopper 实证主义 Kernel 调优知识库）](https://github.com/mit-han-lab/KernelWiki)（[快照](https://github.com/mit-han-lab/kernel-design-agents)） | `skill` | `nvidia-gpu`, `methodology-only` | `methodology`, `kernel-opt` | KDA 子模块，硬件经验仅针对 NVIDIA Blackwell/Hopper；昇腾侧仅借鉴其实证主义证据边界准则（历史经验仅作先验线索，冲突时以目标机实测为准）。 |
| A | [NVIDIA/TileGym（Question-Gated 检索与实测优先 Agent 方法论）](https://github.com/NVIDIA/TileGym) | `skill` | `nvidia-gpu`, `methodology-only` | `methodology`, `agent-skill` | 仅借鉴其 Think First, Query Second, Measure Everything 代理闭环方法论（防止脱离 Profiling 机械套清单）；仓内 Kernel 代码面向 NVIDIA GPU。 |


---

## 前沿学术论文（核心 AI 负载与 LLM-for-Kernel）

> 聚焦 Attention/MLA/NSA、非对称硬件流水、MoE 通算重叠、低比特量化与精简高权威 LLM/RL 自动化算子生成论文（已剔除冗余早期基准）。（数据源：[`data/papers.yaml`](data/papers.yaml)）

| 权重 | 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |
| :---: | :--- | :---: | :--- | :--- | :--- |
| **S** | [FlashAttention-4: Algorithm and Kernel Pipelining Co-Design for Asymmetric Hardware Scaling](https://arxiv.org/abs/2603.05451) | `paper` | `nvidia-gpu`, `methodology-ref` | `attention`, `async-pipeline`, `asymmetric-scaling`, `cute-dsl` | 针对矩阵算力与特殊函数/访存带宽非对称扩展提出异步流水与软件 exp 多项式近似，与昇腾 AIC 强/AIV 受限痛点高度同构。 |
| **S** | [Native Sparse Attention: Hardware-Aligned and Natively Trainable Sparse Attention](https://arxiv.org/abs/2502.11089) | `paper` | `cross-platform` | `attention`, `sparse-attention`, `hardware-aligned` | DeepSeek 提出的硬件对齐原生稀疏注意力（NSA），通过块级压缩/选择/滑窗访存大幅提升长上下文算子硬件利用率。 |
| **S** | [DeepSeek-V3 Technical Report（MLA / 细粒度 FP8 / DualPipe 通算重叠）](https://arxiv.org/abs/2412.19437) | `paper` | `cross-platform` | `mla`, `fp8`, `moe`, `comm-overlap` | 定义当代大模型算子三大核心战场：MLA 压缩注意力、细粒度 FP8 矩阵乘与 MoE 双流水通算重叠。 |
| **S** | [W4A16 Mixed-Precision Matrix Multiplication on Decoupled Architecture: Kernel Design and Memory Bottleneck Analysis for Ascend NPUs](https://arxiv.org/abs/2601.16536) | `paper` | `910B`, `Atlas-A2` | `gemm`, `quantization`, `memory-bottleneck` | 针对 AIC/AIV 分离架构剖析 W4A16 混合精度矩阵乘的访存瓶颈，给出反量化与 Cube 协同的高效 Kernel 设计。 |
| **S** | [KernelBench: Can LLMs Write Efficient GPU Kernels?](https://arxiv.org/abs/2502.10517) | `paper` | `cross-platform` | `llm-for-kernels`, `benchmark` | AI 写 Kernel 领域的行业基准（fast_p 指标与分级评测），确立正确性与硬件加速比联合打分范式。 |
| **S** | [MultiKernelBench: A Multi-Platform Benchmark for Kernel Generation](https://arxiv.org/abs/2507.17773) | `paper` | `910B`, `cross-platform` | `llm-for-kernels`, `benchmark`, `ascend-c` | 首个横跨 CUDA / Ascend C / Pallas TPU 的多硬件算子生成基准，揭示跨平台语料稀疏与少样本提示规律。 |
| **S** | [Kevin: Multi-Turn RL for Generating CUDA Kernels](https://arxiv.org/abs/2507.11948) | `paper` | `cross-platform` | `llm-for-kernels`, `rl`, `anti-hacking` | 多轮强化学习迭代调优 Kernel 的代表作，系统解决代理静默回退 PyTorch 与 Reward Hacking 作弊问题。 |
| **S** | [AscendOptimizer: Episodic Agent for Ascend NPU Operator Optimization](https://arxiv.org/abs/2603.23566) | `paper` | `910B` | `llm-for-kernels`, `agent`, `tiling` | 面向已有算子的自动化调优 Agent，结合 Profiling 闭环搜索 Host Tiling、Rewind 消融归因并沉淀情景经验卡。 |
| **S** | [AgenticCANN: Automated Ascend C Operator Generation via Knowledge-Augmented Agentic Evolution](https://arxiv.org/abs/2607.26661) | `paper` | `910B` | `llm-for-kernels`, `agent`, `ascend-c` | 采用分层领域知识路由与阶段自适应演化策略，弥补低语料环境下大模型生成 Ascend C 算子的能力缺口。 |
| **S** | [CANN Bench: Benchmarking Agent Generated Kernels against Real NPU and Algorithmic Limits](https://arxiv.org/abs/2607.20518) | `paper` | `910B` | `benchmark`, `verification`, `ascend-c` | 建立编译通过率、全用例精度与硬件真实加速比三维评测基准，严厉拦截偷调高层 API 或单 Shape 硬编码。 |
| A | [FlashAttention-3: Fast and Accurate Attention with Asynchrony and Low-precision](https://arxiv.org/abs/2407.08608) | `paper` | `nvidia-gpu`, `methodology-ref` | `attention`, `async-pipeline`, `fp8` | 异步流水掩盖与 FP8 低精度 Attention 的经典 Hopper 基线论文，作为 FA4 的前置理论基础保留。 |
| A | [Serving Large Language Models on Huawei CloudMatrix384](https://arxiv.org/abs/2506.12708) | `paper` | `Atlas-A3` | `architecture`, `llm-serving`, `cluster` | 系统性介绍华为 CloudMatrix384 超节点架构、多 Die 互联带宽特性及大模型推理通信/算子协同优化。 |
| A | [AscendCraft: Automatic Ascend NPU Kernel Generation via DSL-Guided Transcompilation](https://arxiv.org/abs/2601.22760) | `paper` | `910B` | `llm-for-kernels`, `dsl`, `compiler` | 通过轻量级抽象 DSL 对片上执行语义建模并转译降维至 Ascend C，绕过 LLM 直接手写底层语法的高失败率。 |
| A | [AscendGYM: A Cost-Aware Kernel Optimization Benchmark for Real-World Workloads on Ascend NPUs](https://arxiv.org/abs/2611.17621) | `paper` | `910B` | `benchmark`, `llm-for-kernels`, `cost-aware` | 引入 Speedup-Token Score（STS）指标，衡量 Agent 以最少搜索与编译成本换取真实硬件加速比的效率。 |


---

## PPT 讲义、分享视频与深度博客

> 以网址形式收录高含金量的达芬奇微架构、异步流水协同、MLA/MoE 融合与 Agent 实测调优深度博客与官方教程，拒绝大体积二进制文件入库。（数据源：[`data/ppts_and_talks.yaml`](data/ppts_and_talks.yaml)）

| 权重 | 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |
| :---: | :--- | :---: | :--- | :--- | :--- |
| **S** | [FlashAttention-4 官方技术博客（Tri Dao：非对称扩展、异步流水与 CuTe DSL）](https://tridao.me/blog/2026/flash4/) | `blog` | `nvidia-gpu`, `methodology-ref` | `attention`, `async-pipeline`, `cute-dsl` | 拆解 FA4 针对算力/SFU/带宽非对称扩展设计的异步流水线与软件指数近似，是理解昇腾 AIC/AIV 协同调优的优质跨平台读物。 |
| **S** | [ResearchBoost-Agent 深度技术博客（Ascend 910C 实测调优与冻结裁判防作弊）](https://ydove0324.github.io/hx_resume/blog/researchboost/) | `blog` | `Atlas-A2`, `Atlas-A3`, `cross-platform` | `agent`, `profiling`, `anti-hacking` | 详解如何用冻结裁判（frozen judge）杜绝 Agent Reward Hacking，并分享昇腾 910C 上的端到端实测调优闭环经验。 |
| **S** | [vLLM-Ascend 开发者指南源码（自定义算子、MLA/MoE 与图融合实战）](https://github.com/vllm-project/vllm-ascend/tree/main/docs/source/developer_guide) | `doc` | `Atlas-A2`, `Atlas-A3`, `Atlas-A5` | `llm-serving`, `mla`, `moe`, `fusion` | 直达 vLLM-Ascend 开发者指南目录，涵盖自定义融合算子接入、MLA/MoE 调度与图编译优化实践。 |
| A | [Triton-Ascend 官方调优教程集（UB 约束、对角线调度与 DSL 扩展）](https://github.com/Ascend/triton-ascend-ops/tree/main/tutorial) | `doc` | `910B`, `Atlas-A2`, `Atlas-A3` | `triton`, `tiling`, `ub-constraint` | 官方 Triton-Ascend 实战教程目录，覆盖基础示例、UB 容量约束调优最佳实践与昇腾 DSL 扩展用法。 |
| A | [NVIDIA TileGym 技术博客（Tile 编程与实测驱动 Agent 优化实践）](https://github.com/NVIDIA/TileGym/tree/main/blog) | `blog` | `nvidia-gpu`, `methodology-only` | `methodology`, `tile`, `agent-skill` | 记录 Tile 级算子编程与 Question-Gated 检索实践，仅借鉴其先分析、再检索、全实测的 Agent 优化方法论。 |
