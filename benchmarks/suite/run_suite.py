#!/usr/bin/env python3
"""Portable one-command Ascend 910B (DAV_2201) microbenchmark runner.

Usage (on Ascend 910B3 + CANN 9.1.0 or Ascend 910B4 + CANN 9.2.1):
    source /usr/local/Ascend/cann/set_env.sh
    python3 benchmarks/suite/run_suite.py --out-dir benchmarks/910b3_microbench
    python3 benchmarks/suite/run_suite.py --only MB-13,MB-14 --out-dir /tmp/smoke
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

SUITE_DIR = Path(__file__).resolve().parent
SRC_DIR = SUITE_DIR / "src"
sys.path.insert(0, str(SUITE_DIR))
from prof_util import run_msprof, summarize_rows, write_csv


def detect_cann_root() -> str:
    for env_key in ("ASCEND_HOME_PATH", "ASCEND_TOOLKIT_HOME"):
        v = os.environ.get(env_key, "").strip()
        if v and os.path.isdir(os.path.join(v, "include")):
            return v
    for cand in ("/usr/local/Ascend/cann", "/usr/local/Ascend/ascend-toolkit/latest"):
        if os.path.isdir(os.path.join(cand, "include")):
            return os.path.realpath(cand)
    raise RuntimeError("Could not detect CANN root. Please source set_env.sh or set ASCEND_HOME_PATH.")


def compile_bin(cann_root: str, srcs, out_bin: str):
    if isinstance(srcs, (str, Path)):
        srcs = [str(srcs)]
    else:
        srcs = [str(s) for s in srcs]
    cmd = [
        "bisheng", "-x", "asc", "--npu-arch=dav-2201", "-O2",
        f"-I{cann_root}/include", f"-L{cann_root}/lib64",
        "-lruntime", "-lascendcl", "-lstdc++", "-lm",
    ] + srcs + ["-o", out_bin]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"bisheng failed for {srcs}:\n{r.stderr[-2000:]}")


def write_env_probe(out_dir: Path, cann_root: str):
    sections = []
    for title, cmd in [
        ("DATE", "date -u +%Y-%m-%dT%H:%M:%SZ"),
        ("NPU-SMI", "npu-smi info"),
        ("CANN VERSION", f"ls -l /usr/local/Ascend/cann 2>/dev/null || true; cat {cann_root}/aarch64-linux/ascend_toolkit_install.info 2>/dev/null || cat {cann_root}/version.info 2>/dev/null || true"),
        ("BISHENG", "bisheng --version 2>&1 | head -n 5"),
        ("SOC INI SUMMARY", f"grep -E '^(SoC_version|Short_SoC_version|NpuArch|ai_core_cnt|cube_core_cnt|vector_core_cnt|memory_size|l2_size|cube_freq|vec_calc_size|l1_size|ub_size)=' {cann_root}/opp/built-in/op_impl/ai_core/tbe/config/ascend910b/aic-ascend910b*.ini 2>/dev/null | head -n 30 || true"),
    ]:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        sections.append(f"=== {title} ===\n{(r.stdout or r.stderr).strip()}")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "ENV_PROBE.txt").write_text("\n".join(sections) + "\n", encoding="utf-8")


def run_mb13(cann_root: str, build_dir: Path, out_dir: Path):
    exe = str(build_dir / "mb13")
    compile_bin(cann_root, SRC_DIR / "mb13.cpp", exe)
    prof_rows, _ = run_msprof(exe, str(build_dir / "p13"))
    labels = [
        ("noop_loop", "mb13_noop"),
        ("PipeBarrier<PIPE_V>", "mb13_pb_v"),
        ("PipeBarrier<PIPE_MTE2>", "mb13_pb_mte2"),
        ("PipeBarrier<PIPE_MTE3>", "mb13_pb_mte3"),
        ("PipeBarrier<PIPE_ALL>", "mb13_pb_all"),
        ("Set+Wait MTE2_V", "mb13_ev_mte2_v"),
        ("Set+Wait V_MTE3", "mb13_ev_v_mte3"),
        ("Set+Wait MTE2_MTE3", "mb13_ev_mte2_mte3"),
        ("Set+Wait MTE3_MTE2", "mb13_ev_mte3_mte2"),
        ("Set+Wait MTE2_S", "mb13_ev_mte2_s"),
        ("Set+Wait S_V", "mb13_ev_s_v"),
        ("Set+Wait S_MTE3", "mb13_ev_s_mte3"),
        ("Set+Wait V_S", "mb13_ev_v_s"),
    ]
    out = []
    for label, opf in labels:
        s = summarize_rows(prof_rows, op_filter=opf)
        if not s:
            continue
        ns = round(s["aiv_time_us"], 3)
        s.update({"primitive": label, "ns_per_op": ns, "cycles_per_op_1p5ghz": round(ns * 1.5, 2)})
        out.append(s)
    if not out:
        # fallback: emit raw op-order grouping
        for i in range(len(prof_rows) // 16):
            s = summarize_rows(prof_rows[i * 16:(i + 1) * 16])
            s["primitive"] = prof_rows[i * 16].get("Op Name", f"op_{i}")
            out.append(s)
    write_csv(str(out_dir / "MB-13" / "results.csv"), list(out[0].keys()), out)
    print(f"[DONE] MB-13: {len(out)} rows", flush=True)


def run_mb14(cann_root: str, build_dir: Path, out_dir: Path):
    base_src = (SRC_DIR / "mb14.cpp").read_text(encoding="utf-8")
    out = []
    for nbytes in (0, 16, 32, 64, 128, 256, 512):
        src_p = build_dir / f"mb14_{nbytes}.cpp"
        exe = str(build_dir / f"mb14_{nbytes}")
        if nbytes == 0:
            code = base_src.replace(
                "volatile uint64_t arr[32]; for(int j=0;j<32;++j) arr[j]=(uint64_t)j+pos;",
                "acc ^= pos;",
            ).replace("for(int j=0;j<32;++j) acc ^= arr[j];", "")
        else:
            cnt = nbytes // 8
            code = base_src.replace("arr[32]", f"arr[{cnt}]").replace("j<32", f"j<{cnt}")
        src_p.write_text(code, encoding="utf-8")
        compile_bin(cann_root, src_p, exe)
        prof_rows, _ = run_msprof(exe, str(build_dir / f"p14_{nbytes}"))
        s = summarize_rows(prof_rows)
        s.update({"local_array_bytes": nbytes, "bin_bytes": os.path.getsize(exe)})
        out.append(s)
    write_csv(str(out_dir / "MB-14" / "results.csv"), list(out[0].keys()), out)
    print(f"[DONE] MB-14: {len(out)} rows", flush=True)


def run_mb09(cann_root: str, build_dir: Path, out_dir: Path):
    exe = str(build_dir / "mb09")
    compile_bin(cann_root, SRC_DIR / "mb09.cpp", exe)
    shapes = [
        ("f32_r4_84B", 4, 84, 96), ("u8_r9_24B", 9, 24, 32),
        ("f16_r24576_24B", 512, 24, 32), ("f16_r3001_416B", 64, 416, 448),
        ("bf16_r6821_692B", 32, 692, 736), ("f16_r4096_3072B", 8, 3072, 3072),
        ("i32_r3000_320B", 64, 320, 320), ("f16_r16_n64_384B", 16, 384, 416),
    ]
    prims = [
        "gather_u16_pre", "gather_u16_adds", "gather_u32_pre",
        "gathermask_u16", "transdata_5hd", "copy_or_stitch", "raw_ptr_u32", "getset_u32",
    ]
    out = []
    for idx, (name, rows, rb, sb) in enumerate(shapes):
        prof_rows, _ = run_msprof(f"{exe} {idx}", str(build_dir / f"p09_{idx}"))
        for p in prims:
            s = summarize_rows(prof_rows, op_filter=f"mb09_{p}")
            if not s:
                continue
            onchip_us = max(0.05, s["aiv_vec_us"] + s["aiv_scalar_us"])
            gbs = round((rows * rb / 1e9) / (onchip_us / 1e6), 2)
            s.update({
                "shape": name, "rows": rows, "row_bytes": rb, "src_stride_bytes": sb,
                "in_bytes": rows * sb, "out_bytes": rows * rb, "primitive": p,
                "onchip_gbs_per_core": gbs, "bytes_per_cycle": round(gbs / 1.5, 2),
            })
            out.append(s)
    write_csv(str(out_dir / "MB-09" / "results.csv"), list(out[0].keys()), out)
    print(f"[DONE] MB-09: {len(out)}/64 rows", flush=True)


def run_mb16(cann_root: str, build_dir: Path, out_dir: Path):
    exe = str(build_dir / "mb16")
    compile_bin(cann_root, SRC_DIR / "mb16.cpp", exe)
    ops = [
        ("atomic_all_fp32", "mb16_atomic_all_fp32"), ("atomic_bnd_fp32", "mb16_atomic_bnd_fp32"),
        ("atomic_no_fp32", "mb16_atomic_no_fp32"), ("atomic_all_fp16", "mb16_atomic_all_fp16"),
        ("ws_write_fp32", "mb16_ws_write_fp32"), ("ws_reduce_fp32", "mb16_ws_reduce_fp32"),
    ]
    out = []
    for k in (1, 2, 4, 8, 20, 40):
        prof_rows, stdout = run_msprof(f"{exe} {k}", str(build_dir / f"p16_{k}"))
        acc_str = ([ln for ln in stdout.splitlines() if "MB16 " in ln] or [""])[-1].strip()
        for label, opf in ops:
            s = summarize_rows(prof_rows, op_filter=opf)
            if s:
                s.update({"k": k, "mode": label, "bytes_per_core": 4096, "acc_note": acc_str})
                out.append(s)
    write_csv(str(out_dir / "MB-16" / "results.csv"), list(out[0].keys()), out)
    print(f"[DONE] MB-16: {len(out)} rows", flush=True)


def run_mb17(cann_root: str, build_dir: Path, out_dir: Path):
    exe = str(build_dir / "mb17")
    compile_bin(cann_root, SRC_DIR / "mb17.cpp", exe)
    out = []
    for L in (8, 16, 32, 64, 128, 256, 512, 1024, 4096, 16384):
        prof_rows, stdout = run_msprof(f"{exe} {L}", str(build_dir / f"p17_{L}"))
        acc_str = ([ln for ln in stdout.splitlines() if "MB17 " in ln] or [""])[-1].strip()
        vals = dict(tok.split("=", 1) for tok in acc_str.split() if "=" in tok)
        ops = [("reduce_fp32", "mb17_reduce_fp32", "r32"), ("reduce_fp16", "mb17_reduce_fp16", "r16"),
               ("cast_fp16_fp32_reduce", "mb17_cast_fp16_fp32_reduce", "c32"),
               ("whole_reduce_fp32", "mb17_whole_reduce_fp32", "w32")]
        if L >= 64:
            ops.append(("halving_fold_fp32", "mb17_halving_fold_fp32", "h32"))
        for label, opf, vk in ops:
            s = summarize_rows(prof_rows, op_filter=opf)
            if s:
                s.update({"L": L, "method": label, "expected_sum": float(L), "measured_sum": vals.get(vk, "")})
                out.append(s)
    write_csv(str(out_dir / "MB-17" / "results.csv"), list(out[0].keys()), out)
    print(f"[DONE] MB-17: {len(out)} rows", flush=True)


def run_mb18(cann_root: str, build_dir: Path, out_dir: Path):
    exe = str(build_dir / "mb18")
    compile_bin(cann_root, SRC_DIR / "mb18.cpp", exe)
    configs = [
        (4, 4), (4, 16), (4, 32), (4, 64), (4, 128), (4, 256), (4, 512),
        (16, 16), (16, 32), (16, 64), (16, 128), (16, 256), (16, 512),
        (32, 32), (32, 64), (32, 128), (32, 256), (32, 512),
        (64, 64), (64, 128), (64, 256), (64, 512),
        (128, 128), (128, 256), (128, 512), (512, 512), (512, 1024),
    ]
    out = []
    for w, p in configs:
        prof_rows, _ = run_msprof(f"{exe} {w} {p}", str(build_dir / f"p18_{w}_{p}"))
        s = summarize_rows(prof_rows, op_filter="mb18_write_stride")
        if s:
            s.update({"write_bytes": w, "pitch_bytes": p, "iters": 256, "blocks": 40})
            out.append(s)
    write_csv(str(out_dir / "MB-18" / "results.csv"), list(out[0].keys()), out)
    print(f"[DONE] MB-18: {len(out)} rows", flush=True)


def run_mb02_extra(cann_root: str, build_dir: Path, out_dir: Path):
    """Compile real device-side >4 KiB switch + standalone check via readelf."""
    dev_src = SRC_DIR / "mb02_dev.cpp"
    dev_obj = build_dir / "mb02_dev.o"
    subprocess.check_call([
        "bisheng", "-x", "asc", "--npu-arch=dav-2201", "--cce-aicore-only", "-O2", "-c",
        f"-I{cann_root}/include", str(dev_src), "-o", str(dev_obj),
    ])
    sym_out = subprocess.check_output(["readelf", "-sW", str(dev_obj)], text=True)
    for ln in sym_out.splitlines():
        if "mb02_small_fn" in ln or "mb02_big_switch_4k" in ln:
            print("  [ELF]", ln.strip(), flush=True)
    print(f"[DONE] MB-02 device ELF inspected ({dev_obj})", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="Portable Ascend 910B microbenchmark suite runner")
    ap.add_argument("--only", default="", help="Comma-separated IDs (e.g., MB-09,MB-13,MB-14,MB-16,MB-17,MB-18)")
    ap.add_argument("--out-dir", required=True, help="Output directory for ENV_PROBE.txt and MB-XX CSVs")
    ap.add_argument("--build-dir", default="/tmp/ascend_910b_mb_build", help="Temporary build/msprof workspace")
    args = ap.parse_args()

    cann_root = detect_cann_root()
    out_dir = Path(args.out_dir).resolve()
    build_dir = Path(args.build_dir).resolve()
    build_dir.mkdir(parents=True, exist_ok=True)
    write_env_probe(out_dir, cann_root)
    print(f"[OK] CANN={cann_root} | OUT={out_dir}", flush=True)

    runners = {
        "MB-02E": run_mb02_extra,
        "MB-09": run_mb09,
        "MB-13": run_mb13,
        "MB-14": run_mb14,
        "MB-16": run_mb16,
        "MB-17": run_mb17,
        "MB-18": run_mb18,
    }
    wanted = [x.strip().upper() for x in args.only.split(",") if x.strip()] or list(runners.keys())
    for mid in wanted:
        if mid not in runners:
            print(f"[INFO] {mid}: standalone source available at benchmarks/suite/src/{mid.lower().replace('-', '')}.cpp", flush=True)
            continue
        runners[mid](cann_root, build_dir, out_dir)
    print("[OK] Suite run complete.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
