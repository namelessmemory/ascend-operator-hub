# Ascend Operator Empirical Hub — Agent 操作协议（V7 纯实测版）

> **核心定位（100% 纯实测）**：本仓库只收录经过真实设备测量或线上/开源真机日志证实的绝对红线、量化经验三元组 $\sigma=(c,s,e)$、多步消融轨迹、实测硬件基线与调优元纪律。
>
> **零通用噪声原则**：不包含任何通用教材手册、纯概念文档、外部论文/链接导航目录或无量化证据的 `L3` 猜测；由 `scripts/build_readme.py --check` 与 `scripts/check_freshness.py --offline` 硬门禁拦截。

## 1. 标准 4 步开机检索流程（写代码前必执行）

按顺序调用零第三方依赖 CLI（支持 `--json` 机器可读输出）：

- **Step 0（绝对红线门禁）**：先查当前目标 SoC 与 CANN 版本的已证实实测红线（`version_bug` 仅精确匹配对应 CANN 版本）：
  ```bash
  python scripts/query_hub.py --redlines --soc <SoC> --cann <CANN> --json
  ```
- **Step 1（硬件基线与天花板）**：查询目标芯片 SKU 的核数、SRAM、L1 I-Cache、带宽、算力与实测空核底噪：
  ```bash
  python scripts/query_hub.py --hardware --soc <SoC> --json
  ```
- **Step 2（实测三元组与消融轨迹）**：检索对应算子类别的正例（`verified`）与已证伪反例（`anti_pattern`），并参考相近真机多步消融轨迹：
  ```bash
  python scripts/query_hub.py --skills --soc <SoC> --op-class <op> --json
  python scripts/query_hub.py --traces --soc <SoC> --json
  ```
- **Step 3（调优元纪律）**：阅读 [knowledge/meta_skills.md](knowledge/meta_skills.md)（`MS-01` ~ `MS-07`），严格执行二进制体积检查、2 轮无增益跃迁、每 3 版减法消融与噪声/模式校验。

## 2. 仓库目录（唯一允许资产清单）

| 路径 | 职责 | 准入级别 |
| --- | --- | --- |
| `data/verified_redlines.yaml` | 实测编译器 Bug、精度 WA、越界/OOM/超时与通信红线 | 必须含真实复现或日志证据 |
| `data/empirical_skills.yaml` | 实测三元组 $\sigma=(c,s,e)$（含 `verified` 正例与 `anti_pattern` 反例） | 仅允许 `L1` / `L2` 量化证据 |
| `data/tuning_traces.yaml` | 真机多步优化与回滚消融轨迹 | 必须含前后实测耗时或吞吐 |
| `data/hardware_baselines.yaml` | 各芯片 SKU 实测/已核实天花板与 I-Cache/空核参考 | 注明实测或核验来源 |
| `knowledge/meta_skills.md` | 7 条经实测验证的调优元纪律（`MS-01` ~ `MS-07`） | 绑定具体实测现象 |
| `scripts/build_readme.py` | 零依赖 YAML 校验、`README.md` 生成与纯实测白名单门禁 | `--check` 必过 |
| `scripts/query_hub.py` | 面向 Agent 的精准条件检索 CLI | `--json` 全模式支持 |
| `scripts/check_freshness.py` | 结构、时效（`verified_at`）与溯源 URL 校验 | `--offline` 必过 |

## 3. 回写与防退化硬约束

1. **禁止写入未量化经验**：`empirical_skills.yaml` 的 `evidence_grade` 只允许 `L1`（真机前后对比/严格对照实验）或 `L2`（官方/开源实测报告指标）；任何 `L3` 或无数字条目会被 `build_readme.py --check` 直接拒绝。
2. **禁止版本泛化污染**：`permanence: version_bug` 的红线必须在 `cann_affected` 中精确锁定受影响版本（禁止 `"all"` 或 `"*"`），防止跨版本误拦截或误导。
3. **禁止塞回通用文件**：`data/` 与 `knowledge/` 严格按白名单校验；任何未登记的 `.yaml` 或 `.md` 会触发门禁失败。
4. **提交前必跑门禁**：
   ```bash
   python scripts/build_readme.py --check
   python scripts/check_freshness.py --offline --json
   ```
5. **CI 模板说明**：因受限令牌作用域隔离，CI 工作流模板存放于 `templates/workflows/`。
