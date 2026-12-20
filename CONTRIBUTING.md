# 贡献、准入与去冗杂指南（V2）

本仓库坚持 **“高权重 AI 算子前沿 + 结构化网址 + 零大体积二进制入库”** 原则。所有资源维护在 `data/*.yaml` 中，无需本地 Clone，直接在 GitHub 网页端即可完成录入。

---

## 一、准入与淘汰红线（防膨胀铁律）

- **准入（必须满足至少 1 项）**：
  - 聚焦当下 AI 大模型高频核心负载（Attention/MLA、GEMM/Grouped GEMM、MoE 通算重叠、FP8/FP4/W4A16 量化）。
  - 官方/生产级昇腾核心算子库、模板引擎、DSL 或核心排障工具链（`catlass`、`ops-transformer`、`ops-nn`、`vllm-ascend`、`msprof`、`msSanitizer`、`msProbe` 等）。
  - AI 写 Kernel 领域的权威基准、多轮 RL/Agent 方法论论文或官方/顶校 Skill。
- **拒绝/淘汰**：
  - 传统 HPC 科学计算（如并行前缀和、FP32 近似计算）、非主流冷门算子。
  - 底层 Profiler 二次开发 SDK 或入门级大杂烩样例仓。
  - 与现有 `S` 级条目高度重叠的重复综述或封装 Skill。
- **权重分级（`tier`）**：
  - `S`：必读核心 / 一线生产源码 / 领域标杆论文或官方工具。
  - `A`：重要参考 / 跨平台方法论 / 补充样例或前沿探索。

---

## 二、直接在 GitHub 网页端新增一条网址

1. 进入对应的 `data/*.yaml` 文件：
   - 官方文档与 Profiling/排障工具链：`data/docs_and_tools.yaml`
   - 生产级算子库、模板引擎与 DSL：`data/core_ops_and_dsl.yaml`
   - Agent Skills 与方法论：`data/skills.yaml`
   - 前沿学术论文：`data/papers.yaml`
   - 大会 PPT / 分享视频 / 深度博客：`data/ppts_and_talks.yaml`
2. 点击右上角 **Edit this file（铅笔图标）**，在 `items:` 列表末尾按以下格式追加一条（**请保持单行双引号字符串与行内数组格式**）：

```yaml
  - title: "资源标题"
    url: "https://..."
    archive_url: ""              # 易失效 PPT/博客建议存一个 web.archive.org 快照链接
    tier: "S"                    # 允许值: S | A
    type: "ppt"                  # 允许值: doc | tool | repo | skill | paper | ppt | video | blog
    topics: ["msprof", "tiling"] # 主题标签，至少 1 个
    soc: ["910B", "Atlas-A2"]    # 适用硬件，跨平台标杆写 ["cross-platform"]，通用工具写 ["generic"]
    cann: "8.0+"                 # 可选：适用的 CANN 版本
    tldr: "一句话总结核心干货、硬件/版本边界与适用场景。"
    added_at: "2026-12"
```

3. 提交保存即可。若本地拉取过仓库，可运行以下命令校验 YAML 并同步更新 `README.md`：

```bash
python scripts/build_readme.py
python scripts/build_readme.py --check
```

---

## 三、启用 GitHub Actions 自动巡检与校验（可选）

因初始 OAuth Token 默认不含 `workflow` 权限，两条工作流模板保存在 `templates/workflows/` 下：

- `templates/workflows/check-links.yml`：每周自动运行 `lychee` 巡检所有外链。
- `templates/workflows/build-docs.yml`：在修改 `data/*.yaml` 时自动校验 `tier`/字段合法性及 `README.md` 是否同步。

**启用方法（任选其一）：**
1. **GitHub 网页端**：点击仓库顶部 `Actions` → `set up a workflow yourself`，将模板内容复制到 `.github/workflows/`。
2. **命令行**：执行 `gh auth refresh -s workflow` 授权 `workflow` 权限后，将文件移入 `.github/workflows/` 推送即可。
