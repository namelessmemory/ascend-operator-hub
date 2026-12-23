#!/usr/bin/env python3
"""Zero-dependency msprof wrapper & CSV summarizer for Ascend 910B microbenchmarks."""
import csv
import glob
import os
import shutil
import statistics
import subprocess


def run_msprof(app_cmd, out_dir, aic_metrics="PipeUtilization", ai_core="on"):
    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    cmd = ["msprof", f"--output={out_dir}", f"--ai-core={ai_core}"]
    if ai_core == "on" and aic_metrics:
        cmd.append(f"--aic-metrics={aic_metrics}")
    cmd.append(f"--application={app_cmd}")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(
            f"msprof failed ({r.returncode}): {cmd}\n{r.stdout[-600:]}\n{r.stderr[-600:]}"
        )
    csvs = sorted(glob.glob(os.path.join(out_dir, "PROF_*", "mindstudio_profiler_output", "op_summary_*.csv")))
    if not csvs:
        raise RuntimeError(f"No op_summary CSV found in {out_dir}\n{r.stdout[-400:]}")
    with open(csvs[-1], newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f)), r.stdout


def summarize_rows(rows, op_filter=None):
    sel = [r for r in rows if op_filter in r.get("Op Name", "")] if op_filter else list(rows)
    if not sel:
        return None

    def fval(r, k):
        try:
            return float(str(r.get(k, "0")).strip())
        except Exception:
            return 0.0

    durs = [fval(r, "Task Duration(us)") for r in sel]
    n = len(durs)
    hot_slice = sel[8:] if n > 8 else sel[n // 2:]

    def med(k):
        return round(statistics.median([fval(r, k) for r in hot_slice]), 4)

    def first_v(k):
        return round(fval(sel[0], k), 4)

    return {
        "n_calls": n,
        "first_us": round(durs[0], 4),
        "start_us": round(statistics.median(durs[:min(5, n)]), 4),
        "hot_us": round(statistics.median(durs[8:]) if n > 8 else statistics.median(durs[n // 2:]), 4),
        "calls_us": ";".join(f"{x:.3f}" for x in durs[:16]),
        "first_aiv_icache_miss": first_v("aiv_icache_miss_rate"),
        "hot_aiv_icache_miss": med("aiv_icache_miss_rate"),
        "aiv_time_us": med("aiv_time(us)"),
        "aiv_scalar_us": med("aiv_scalar_time(us)"),
        "aiv_vec_us": med("aiv_vec_time(us)"),
        "aiv_mte2_us": med("aiv_mte2_time(us)"),
        "aiv_mte3_us": med("aiv_mte3_time(us)"),
        "aic_time_us": med("aicore_time(us)"),
        "aic_scalar_us": med("aic_scalar_time(us)"),
        "aic_mte1_us": med("aic_mte1_time(us)"),
        "aic_mte2_us": med("aic_mte2_time(us)"),
        "aic_fixpipe_us": med("aic_fixpipe_time(us)"),
        "aic_icache_miss": first_v("aic_icache_miss_rate"),
        "task_type": sel[0].get("Task Type", ""),
        "block_num": sel[0].get("Block Num", ""),
    }


def write_csv(path, fieldnames, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
