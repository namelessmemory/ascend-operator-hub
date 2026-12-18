# 贡献与录入指南（30 秒免 Clone 上手）

本仓库坚持 **“只存结构化网址、不存大体积二进制文件”** 原则。所有资源都维护在 `data/*.yaml` 中，你甚至**不需要把仓库 clone 到本地**，直接在 GitHub 网页端即可完成录入。

---

## 一、直接在 GitHub 网页端新增一条网址

1. 进入对应的 `data/*.yaml` 文件：
   - 官方文档 / `msprof` 工具链：`data/docs_and_tools.yaml`
   - Agent Skills 与方法论：`data/skills.yaml`
   - 论文（arXiv / 顶会）：`data/papers.yaml`
   - Triton / TileLang / 开源实战案例：`data/dsl_and_cases.yaml`
   - 大会 PPT / 分享视频 / 博客：`data/ppts_and_talks.yaml`
2. 点击右上角 **Edit this file（铅笔图标）**，在 `items:` 列表末尾按以下格式追加一条（**请保持单行双引号字符串与行内数组格式**）：

```yaml
  - title: "资源标题"
    url: "https://..."
    archive_url: ""              # 强烈建议为易失效的 PPT/个人博客顺手存一个 web.archive.org 快照链接
    type: "ppt"                  # 允许值: doc | tool | repo | skill | paper | ppt | video | blog
    topics: ["msprof", "tiling"] # 主题标签，至少 1 个
    soc: ["910B", "Atlas-A2"]    # 适用硬件，通用资源写 ["generic"]
    cann: "8.0+"                 # 可选：适用的 CANN 版本
    tldr: "一句话总结核心内容与适用场景。"
    added_at: "2026-12"
```

3. 提交保存即可。若本地拉取过仓库，可运行以下命令校验 YAML 并同步更新 `README.md`：

```bash
python scripts/build_readme.py
python scripts/build_readme.py --check
```

---

## 二、启用 GitHub Actions 自动巡检与校验（可选）

为避免初始推送因 OAuth Token 缺少 `workflow` 权限被 GitHub 拦截，两条自动化工作流模板保存在 `templates/workflows/` 下：

- `templates/workflows/check-links.yml`：每周自动运行 `lychee` 巡检所有外链，失效链接会直接标红提醒。
- `templates/workflows/build-docs.yml`：在修改 `data/*.yaml` 时自动校验字段合法性及 `README.md` 是否同步。

**启用方法（任选其一）：**
1. **GitHub 网页端**：点击仓库顶部 `Actions` → `set up a workflow yourself`，分别复制 `templates/workflows/check-links.yml` 与 `build-docs.yml` 的内容保存到 `.github/workflows/`。
2. **命令行**：执行 `gh auth refresh -s workflow` 授权 `workflow` 权限后，将文件移入 `.github/workflows/` 推送即可。
