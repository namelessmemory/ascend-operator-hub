# 贡献与公开纯实测准入规范（V8）

本仓库由 **GitHub Actions（`.github/workflows/build-docs.yml` 与 `check-links.yml`）** 和 **本地零依赖门禁脚本 `scripts/build_readme.py`** 双重守护。任何不符合纯实测标准的提交会被直接拒绝。

## 1. 硬门禁规则（代码级强制拦截）

1. **目录白名单**：
   - `data/` 仅允许：`verified_redlines.yaml`、`empirical_skills.yaml`、`tuning_traces.yaml`、`measured_hw_limits.yaml`。
   - 严禁重建 `knowledge/` 目录或塞入纯概念 Markdown、论文网址清单、PPT 列表。
2. **量化证据正则强校验（`build_readme.py`）**：
   - `empirical_skills.yaml` 的 `evidence` 必须同时命中**物理/性能单位或数字指标**（`µs`/`ms`/`ns`/`s`/`%`/`x`/`TFLOPS`/`GiB`/`MB`/`KiB`/`cycles`/`B/cyc`/`TB/s`/`tok/s`/`MFU`/`MBU`/`NLL`/`PPL`/`KL`/`WA`/`507014`/`65535` 等）。
   - `evidence_grade: "L1"` 必须额外命中**对比/变化/阈值标记**（`->` / `→` / `vs` / `+/-数字` / `倍数x` / 比较符 / 明确吞吐或周期指标）。纯定性表述（如“显著提速”、“效果立竿见影”）会被 `--check` 直接拒绝。
3. **来源分级与文件级 URL 强校验**：
   - 所有 4 个 YAML 的每条记录必须标注 `provenance: "public_verified"` 或 `"first_party"`。
   - `public_verified` 必须提供**文件级 `https://` URL**（GitHub 链接必须至少包含 3 段路径，严禁只给 `https://github.com/<owner>/<repo>` 裸仓库根地址）。
4. **硬件边界零 `TBD` 门禁**：
   - `data/measured_hw_limits.yaml` 任意字段严禁出现 `TBD` 或 `TODO`，`measured_value` 必须含真实量化数字与单位。
5. **红线版本精确锁定**：
   - `permanence: "version_bug"` 的红线严禁将 `cann_affected` 设为 `"all"` / `"*"` / `"any"`，防止跨版本误报。
6. **负样本自测**：
   - `python scripts/build_readme.py --self-test` 会自动构造 4 类非法样本（纯定性 `evidence`、裸仓库 URL、含 `TBD` 硬件边界、通配 `version_bug`），断言门禁脚本全部拦截报错。

## 2. 本地校验命令

```bash
python scripts/build_readme.py
python scripts/build_readme.py --check
python scripts/build_readme.py --self-test
python scripts/check_freshness.py --offline --json
```
