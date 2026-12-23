# 贡献与纯实测准入规范（V7）

本仓库只接收**真实测试出来的数据**。提交任何 PR/Commit 前请先对照以下硬性门槛。

## 1. 一票否决清单（CI / 门禁直接拒绝）

以下内容严禁入仓：

- 通用教材知识、芯片概念科普、纯 API 用法说明或论文摘要列表。
- 仅有外部网址、无实测数据的资源导航文件。
- 无具体数字（耗时、`µs`/`ms`、周期、带宽百分比、TFLOPS、加速比、`.o` 体积、得分波动或失败/WA 复现）的 `L3` 主观猜测或经验口号。
- 向 `data/` 或 `knowledge/` 新增白名单之外的文件。
- 涉及 `version_bug` 红线却将 `cann_affected` 写成 `"all"` 或 `"*"`。

## 2. 允许的文件白名单

- `data/verified_redlines.yaml`
- `data/empirical_skills.yaml`
- `data/tuning_traces.yaml`
- `data/hardware_baselines.yaml`
- `knowledge/meta_skills.md`

## 3. 各数据集必填字段契约

### `data/verified_redlines.yaml`
每条红线必须包含：
- `id`（全局唯一）、`title`
- `redline_class`：`compiler_bug_wa` | `precision_wa` | `illegal_access_oom` | `hang_sync`
- `permanence`：`version_bug` | `hw_isa_law`
- `soc`（列表）、`cann_affected`（列表；`version_bug` 禁止 `"all"` / `"*"`）
- `symptom`、`trigger_condition`、`forbidden_action`、`safe_alternative`
- `repro_evidence`、`verified_at`（`YYYY-MM`）、`source`

### `data/empirical_skills.yaml`
每条经验三元组 $\sigma=(c,s,e)$ 必须包含：
- `id`（全局唯一）、`title`
- `kind`：`verified` | `anti_pattern`
- `evidence_grade`：`L1` | `L2`（严禁 `L3`）
- `soc`（列表）、`cann_versions`（列表）、`op_class`（列表）
- `condition`（$c$）、`strategy`（$s$）、`evidence`（$e$，必须含实测数字或失败证据）
- `verified_at`（`YYYY-MM`）、`source`

### `data/tuning_traces.yaml`
每条多步消融轨迹必须包含：
- `id`（全局唯一）、`title`、`soc`（列表）、`cann_versions`（列表）、`op_class`（列表）
- `baseline`、`final_result`、`steps`（步骤列表，建议含回滚/证伪步骤）、`verified_at`（`YYYY-MM`）、`source`

### `data/hardware_baselines.yaml`
每条 SKU 基线必须包含：
- `sku`（全局唯一）、`soc`（列表）、`arch`
- `aic_cores`、`aiv_cores`、`hbm_gb`、`ub_kb_physical`、`ub_kb_safe`、`l1_kb`、`l0_kb`、`l2_mb`、`icache_kb`
- `hbm_bw_gbs_ref`、`cube_fp16_tflops_ref`、`vec_fp16_tflops_ref`、`launch_empty_us_ref`、`dma_align_best`
- `verified_at`（`YYYY-MM`）、`source`

## 4. 本地校验流程

```bash
python scripts/build_readme.py
python scripts/build_readme.py --check
python scripts/check_freshness.py --offline --json
```
