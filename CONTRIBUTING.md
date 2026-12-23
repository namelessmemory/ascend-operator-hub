# 贡献与 910B Ascend C++ 纯实测准入规范（V11）

本仓库由 **GitHub Actions（`.github/workflows/build-docs.yml` 与 `check-links.yml`）** 与 **本地零依赖门禁脚本 `scripts/build_readme.py`** 双重守护。

## 1. 硬门禁规则（7/7 负样本代码级强拦截）

1. **910B / Atlas-A2 Ascend C++ 纯净度门禁**：`data/*.yaml` 严禁出现非 910B 代际或 Python DSL 关键字（`910C` / `Atlas-A3` / `Ascend-950` / `Atlas-A5` / `310P` / `Triton` / `TileLang`）。
2. **目录白名单**：`data/` 仅允许 `verified_redlines.yaml`、`empirical_skills.yaml`、`tuning_traces.yaml`、`measured_hw_limits.yaml`；禁止重建 `knowledge/`。
3. **量化证据正则强校验**：`empirical_skills.yaml` 全量 `L1`，`evidence` 必须同时命中物理/性能单位与对比/变化标记。
4. **来源分级与文件存在强校验**：
   - `public_verified` 必须提供文件级 `https://` URL（禁止裸 GitHub 仓库根地址）。
   - `first_party` 必须指向仓库内真实存在且非空的 `benchmarks/**` 原始 CSV/探针文件，并诚实标注实测 `soc` 与 `cann_versions`（如 `Ascend910B4` + `9.2.1`）。
5. **硬件边界零 `TBD` 门禁** + **`version_bug` 精确锁 CANN 版本**。
6. **负样本自测**：`python scripts/build_readme.py --self-test` 自动验证 7 类非法样本（含 CSV `aiv_time_us > hot_us` 与 `block_dim != block_num`）全部拦截报错。

## 2. 本地校验命令

```bash
python scripts/build_readme.py
python scripts/build_readme.py --check
python scripts/build_readme.py --self-test
python scripts/check_freshness.py --offline --json
```
