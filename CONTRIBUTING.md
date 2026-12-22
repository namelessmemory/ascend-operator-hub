# 贡献、准入与硬件隔离指南（V4）

本仓库定位为 **“纯参考型昇腾 AI 算子知识库”**，坚持 **高信噪比 + 离线技术手册 + 硬件代际硬隔离 + 零大体积二进制入库** 原则。所有外部参考资源维护在 `data/*.yaml` 中，离线微架构与算子模式知识维护在 `knowledge/*.md` 中。

---

## 一、准入、淘汰与硬件隔离红线

- **准入（必须满足至少 1 项）**：
  - 聚焦当下 AI 大模型高频核心算子负载（Attention / MLA / DSA / NSA、GEMM / Grouped GEMM、MoE 通算重叠、FP8 / HiF8 / FP4 / W4A16 量化）。
  - 官方/生产级昇腾核心算子库、模板引擎、编译/JIT 底座、通信库、DSL 或核心排障/Profiling 工具链（`catlass`、`ops-transformer`、`ops-nn`、`ops-math`、`hcomm`、`pto-isa`、`pypto`、`AscendNPU-IR`、`vllm-ascend`、`sgl-kernel-npu`、`FlagGems`、`triton-lang/triton-ascend`、`tilelang-ascend`、`DeepGEMM-Ascend`、`DeepEP-Ascend`、`FlashMLA`、`DeepJIT`、`DeepSelect`、`msprof`、`msopprof`、`msSanitizer`、`msProbe` 等）。
  - 高权威跨硬件算法/架构论文与深度技术报告（如 `FlashAttention-4`、`DeepSeek-V3`、`NSA`、`W4A16 on Ascend`、`CloudMatrix384`、`FlashMLA` 昇腾深度报告）。
- **拒绝/淘汰**：
  - **全流程 Agent 工作流 Skill、Prompt 规范或防作弊治理清单**（本仓只做参考知识库，不规定宿主 Agent 的执行流程）。
  - **LLM-for-Kernel / RL 自动写核 / 评测基准元论文**（如 `KernelBench`、`MultiKernelBench`、`Kevin`、`AscendOptimizer`、`AgenticCANN`、`CANN Bench`、`AscendCraft`、`AscendGYM` 等）。
  - **个人二次打包案例仓、已废弃/停更镜像**（如旧 `Ascend/triton-ascend`）。
  - **已被替代的早期基线论文**（如已有 FA4 时不重复保留 FA3）以及传统 HPC 科学计算算子。
  - **严禁提交大体积 PDF / PPT 二进制文件**。
- **硬件代际与跨平台硬隔离（`soc` 必填规范）**：
  - 昇腾硬件严格区分：`910B` / `Atlas-A2`、`910C` / `Atlas-A3`、`Ascend-950` / `Atlas-A5`（如 `DeepGEMM-Ascend`、`DeepEP-Ascend`、`FlashMLA` main 分支仅面向 Ascend 950 / CANN 9.2+–9.3+，严禁标成 `910B` / `Atlas-A2`）。
  - 仅用于算法/架构参照的非昇腾资源必须显式加标：`nvidia-gpu` 搭配 `methodology-ref`（或与具体芯片无关的理论/标准标 `cross-platform`；通用工具标 `generic`）。
- **权重分级（`tier`）**：
  - `S`：一线生产源码 / 核心工具链 / 必读架构报告与代表性论文。
  - `A`：重要参考 / 补充底座 / 跨硬件算法标杆。

---

## 二、新增或修订一条外部资源

1. 编辑对应的 `data/*.yaml` 文件（保持**单行双引号字符串与行内数组格式**，兼容零依赖标准库 YAML 解析器）：
   - 官方文档与 Profiling / 排障工具链：`data/docs_and_tools.yaml`
   - 生产级算子库、模板引擎、编译/通信底座与 DSL：`data/core_ops_and_dsl.yaml`
   - 核心 AI 算子与硬件架构论文：`data/papers.yaml`
   - 深度技术报告与架构解析博客：`data/deep_dives.yaml`
2. 录入模板：

```yaml
  - title: "资源标题"
    url: "https://..."
    archive_url: ""              # 可选：镜像仓或英文版/快照链接
    tier: "S"                    # 允许值: S | A
    type: "doc"                  # 允许值: doc | tool | repo | paper | ppt | video | blog
    topics: ["attention", "mla"] # 主题标签，至少 1 个
    soc: ["910B", "Atlas-A2"]    # 严格按硬件隔离规范填写
    cann: "9.0+"                 # 可选：适用的 CANN 版本
    tldr: "一句话总结核心干货、硬件/版本边界与适用场景。"
    added_at: "2026-12"
```

3. 本地同步、校验与检索命令：

```bash
python scripts/build_readme.py
python scripts/build_readme.py --check
python scripts/query_hub.py --soc Atlas-A2 --topic mla --include-ref
python scripts/query_hub.py --scope knowledge --keyword "skip-scale"
python scripts/query_hub.py --scope all --soc Atlas-A5 --json
```

> `build_readme.py --check` 会同时校验 YAML Schema、重复 URL、本地 `knowledge/*.md` 清单与 `README.md` 同步状态。

---

## 三、启用 GitHub Actions 自动巡检与校验（可选）

因默认 OAuth Token 可能不含 `workflow` 权限，两条工作流模板保存在 `templates/workflows/` 下：

- `templates/workflows/check-links.yml`：每周自动运行 `lychee` 巡检 `README.md`、`data/*.yaml`、`knowledge/*.md` 与 `CONTRIBUTING.md` 中的外链。
- `templates/workflows/build-docs.yml`：在修改 `data/**`、`knowledge/**` 或脚本时自动校验 Schema、重复 URL、`README.md` 同步以及 `query_hub.py` 冒烟测试。

**启用方法（任选其一）：**
1. **GitHub 网页端**：点击仓库顶部 `Actions` → `set up a workflow yourself`，将模板内容复制到 `.github/workflows/`。
2. **命令行**：执行 `gh auth refresh -s workflow` 授权 `workflow` 权限后，将文件移入 `.github/workflows/` 推送即可。

---

## 新增实战实证 Kernel Skill 三元组 `σ = (c, s, e)`

凡是实机/线上验证过的**量化正向经验（`verified`）**或**翻车/编译器 Bug 禁忌红线（`taboo`）**，均录入 [`data/empirical_skills.yaml`](data/empirical_skills.yaml)（保持单行双引号与行内数组）：

```yaml
  - id: "KS-AREA-001"
    title: "简短标题"
    kind: "anti_pattern"          # 允许值: verified | anti_pattern（绝对红线请写入 data/verified_redlines.yaml）
    tier: "S"                     # 允许值: S | A
    soc: ["910B", "Atlas-A2"]
    cann: "9.1.0"                 # 禁忌红线务必精确锁定版本号（如 "9.1.0"）
    op_class: ["all"]             # 如 ["vector", "reduction"] 或 ["cube", "mix"]
    condition: "适用条件 c（硬件、版本、触发场景、约束边界）"
    strategy: "策略/禁忌 s（必须做什么或严禁做什么）"
    evidence: "实测正反例证据 e（版本号、量化收益或 WA/死锁事故记录）"
    source: "field-tuning"        # 如 field-tuning | Ascend/agent-skills
    added_at: "2026-12"
```

- 录入后运行 `python scripts/build_readme.py` 与 `python scripts/build_readme.py --check` 校验 ID 唯一性、Schema 与 `README.md` 同步。
- 阶段性无收益尝试（如本轮慢了 8%）**禁止**直接标为永久 `taboo`；编译器 Bug 必须精确绑定 `cann` 版本。
