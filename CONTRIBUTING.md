# 贡献、准入与硬件隔离指南（V3）

本仓库坚持 **“Agent-Native + 高权重 AI 算子前沿 + 硬件代际硬隔离 + 零大体积二进制入库”** 原则。所有外部资源维护在 `data/*.yaml` 中，离线本地知识维护在 `SKILL.md` / `AGENTS.md` / `knowledge/*.md` 中。

---

## 一、准入、淘汰与硬件隔离红线

- **准入（必须满足至少 1 项）**：
  - 聚焦当下 AI 大模型高频核心负载（Attention/MLA/NSA、GEMM/Grouped GEMM、MoE 通算重叠、FP8/FP4/W4A16 量化）。
  - 官方/生产级昇腾核心算子库、统一底座、DSL 或核心排障工具链（`catlass`、`ops-transformer`、`ops-nn`、`pto-isa`、`AscendNPU-IR`、`vllm-ascend`、`sgl-kernel-npu`、`FlagGems`、`triton-lang/triton-ascend`、`msprof`、`msopprof`、`msSanitizer`、`msProbe` 等）。
  - 权威跨硬件算法标杆（FA4 / FlashMLA / DeepEP / CUTLASS / FlashInfer）、精简高价值 LLM-for-Kernel 论文或官方/顶校 Agent Skill。
- **拒绝/淘汰**：
  - 传统 HPC 科学计算（如并行前缀和、FP32 近似计算）、非主流冷门算子。
  - 已废弃/待归档或严重滞后的镜像仓库（例如旧 `Ascend/triton-ascend`）。
  - 与现有 `S` 级条目高度重叠的早期基准或重复综述。
  - **严禁提交大体积 PDF / PPT 二进制文件**。
- **硬件代际与跨平台硬隔离（`soc` 必填规范）**：
  - 昇腾硬件严格区分：`910B` / `Atlas-A2`、`Atlas-A3`、`Ascend-950` / `Atlas-A5`（如 `DeepGEMM-Ascend` 仅支持 A5 / CANN 9.3+，严禁标成 `910B`/`Atlas-A2`）。
  - NVIDIA 仓库或论文必须显式加标：`nvidia-gpu` 搭配 `methodology-ref`（算法/架构参照）或 `methodology-only`（仅代理工作流方法论参照），禁止直接标成 `cross-platform`。
  - 跨硬件理论/基准使用 `cross-platform`；与 SoC 无关的通用工具使用 `generic`。
- **权重分级（`tier`）**：
  - `S`：必读核心 / 一线生产源码 / 领域标杆论文或官方工具。
  - `A`：重要参考 / 补充样例 / 跨平台方法论或前沿探索。

---

## 二、新增或修订一条资源

1. 编辑对应的 `data/*.yaml` 文件（保持**单行双引号字符串与行内数组格式**，兼容零依赖标准库 YAML 解析器）：
   - 官方文档与 Profiling/排障工具链：`data/docs_and_tools.yaml`
   - 生产级算子库、模板引擎、编译底座与 DSL：`data/core_ops_and_dsl.yaml`
   - Agent Skills 与方法论：`data/skills.yaml`
   - 前沿学术论文：`data/papers.yaml`
   - 大会 PPT / 分享视频 / 深度博客：`data/ppts_and_talks.yaml`
2. 录入模板：

```yaml
  - title: "资源标题"
    url: "https://..."
    archive_url: ""              # 可选：镜像仓或 web.archive.org 快照链接
    tier: "S"                    # 允许值: S | A
    type: "ppt"                  # 允许值: doc | tool | repo | skill | paper | ppt | video | blog
    topics: ["msprof", "tiling"] # 主题标签，至少 1 个
    soc: ["910B", "Atlas-A2"]    # 严格按硬件隔离规范填写
    cann: "9.0+"                 # 可选：适用的 CANN 版本
    tldr: "一句话总结核心干货、硬件/版本边界与适用场景。"
    added_at: "2026-12"
```

3. 本地同步、校验与检索命令：

```bash
python scripts/build_readme.py
python scripts/build_readme.py --check
python scripts/query_hub.py --soc Atlas-A2 --topic mla --tier S
python scripts/query_hub.py --soc Atlas-A5 --json
```

> `build_readme.py --check` 会同时校验 YAML Schema、重复 URL 与 `README.md` 同步状态。

---

## 三、启用 GitHub Actions 自动巡检与校验（可选）

因默认 OAuth Token 可能不含 `workflow` 权限，两条工作流模板保存在 `templates/workflows/` 下：

- `templates/workflows/check-links.yml`：每周自动运行 `lychee` 巡检所有外链。
- `templates/workflows/build-docs.yml`：在修改 `data/*.yaml` 或脚本时自动校验 Schema、重复 URL、`README.md` 同步以及 `query_hub.py` 冒烟测试。

**启用方法（任选其一）：**
1. **GitHub 网页端**：点击仓库顶部 `Actions` → `set up a workflow yourself`，将模板内容复制到 `.github/workflows/`。
2. **命令行**：执行 `gh auth refresh -s workflow` 授权 `workflow` 权限后，将文件移入 `.github/workflows/` 推送即可。
