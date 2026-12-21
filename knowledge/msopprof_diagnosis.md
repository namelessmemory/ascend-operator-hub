# Profiling, Debugging & Bottleneck Diagnosis Playbook

Follow this **strict order** when developing or optimizing any Ascend operator:
**Correctness (`msprobe`) → Safety (`mssanitizer`) → Single-Op Profile (`msopprof`) → E2E Profile (`msprof` / `msprof-analyze`) → Hypothesis-Driven Tuning**.

---

## 1. Toolchain Quick Selection

| Stage | Tool | Scope | Primary Question Answered |
| :--- | :--- | :--- | :--- |
| **1. Precision** | [`msprobe`](https://github.com/Ascend/msprobe) | Single-op & vLLM/SGLang serving | Where do Tensor / KV Cache values first drift from golden reference? |
| **2. Safety** | [`mssanitizer`](https://gitcode.com/Ascend/mssanitizer) | Ascend C kernel execution | Are there UB/GM out-of-bounds, unaligned accesses, data races, or sync deadlocks? |
| **3. Micro-profile** | [`msopprof`](https://github.com/Ascend/msopprof) | Single operator (real hardware + Simulator) | Which pipe (`AIC`, `AIV`, `MTE2`, `MTE3`, `Scalar`, `FixPipe`) dominates runtime? Are there UB bank conflicts or bubbles? |
| **4. System-profile** | [`msprof`](https://github.com/Ascend/msprof) + [`msprof-analyze`](https://github.com/Ascend/msprof-analyze) | Multi-op / multi-card serving & training | Where are host-launch gaps, memory copies, stream bubbles, and HCCL/MC2 communication stalls? |

Standard CANN single-op CLI invocation examples (`msopprof` is the upstream repo/component name; the executable entry point is `msprof op`):

```bash
# Real-device single-op profiling
msprof op --output=./prof_result ./your_operator_executable

# Simulator instruction-level pipeline capture (when targeting a specific SoC)
msprof op simulator --soc-version=<Ascend910B...> --output=./sim_result ./your_operator_executable
# Inspect generated CSV reports, Roofline data, trace.json, or visualize_data.bin in MindStudio Insight.
```

> Always verify exact CLI flags against your installed CANN version (`msprof op --help`), as option names can shift between CANN 8.x and 9.x.

---

## 2. Core Pipeline Units Reported by `msopprof`

- **`AIC` (Cube)**: Matrix multiply-add execution engine.
- **`AIV` (Vector)**: SIMD element-wise, activation, reduction, dequantization engine.
- **`MTE1`**: Data movement `L1 → L0A / L0B`.
- **`MTE2`**: Data movement `GM (HBM/L2) → L1 / UB` (global loads).
- **`MTE3`**: Data movement `UB / L1 → GM` (global stores).
- **`FixPipe`**: Post-Cube path `L0C → GM / L1` (with optional cast/scale/activation fusion).
- **`Scalar`**: Control flow, loop counters, address calculation, tiling metadata parsing.

---

## 3. Symptom → Root Cause → Action Matrix

| Observed Symptom | Likely Root Cause | Concrete Action |
| :--- | :--- | :--- |
| **High `MTE2` ratio / compute pipes idle** | Memory-bound; poor L1/UB reuse; missing async overlap | Increase tile reuse in L1/UB; enable double/multi-buffering; coalesce contiguous GM loads; verify 32B alignment & avoid scalarized gather/scatter; tune L2 swizzle/grid order. |
| **High `MTE3` saturation** | Excessive intermediate GM write-backs | **Fuse** adjacent epilogue/element-wise ops inside UB or FixPipe; enlarge output tile size; eliminate redundant intermediate tensors. |
| **Low `PipeUtilization` + large trace bubbles** | Under-utilized cores, small `blockDim`, or serial sync chains | Increase active core count / balance load across cores; batch more work per kernel; break unnecessary `PipeBarrier` into targeted `SetFlag` / `WaitFlag` events. |
| **High UB Bank Conflict / Bank Group Conflict ratio** | Multiple lanes hitting the same UB memory bank concurrently | Adjust inner stride away from bad powers of two (add padding); use contiguous Ascend C vector APIs; align vector masks (`SetMask`) to hardware vector width. |
| **`AIC` high while `AIV` low (or vice versa)** | Workload imbalance between decoupled Cube and Vector engines | Check AIC/AIV tile balance; overlap Cube tile $k+1$ with Vector epilogue of tile $k$ (ping-pong pipeline); offload simple casts/scales to FixPipe where supported. |
| **High `Scalar` ratio** | Complex address math or per-element branch loops inside kernel | Precompute tiling & offsets on Host (`op_host`); vectorize masks instead of scalar `if` loops; hoist invariants out of inner loops. |
| **End-to-end slow despite fast single-op** | Host dispatch overhead, frequent small kernels, or HCCL stalls | Fuse small ops; check graph mode / ACLGraph capture; overlap MoE/TP comms with compute (MC2 pattern). |
| **Simulator faster/slower than real hardware** | L2 cache effects, HBM contention, or multi-core skew | Trust **real device wall-clock** timing (with warmup & synchronized events) over simulator estimates. |

---

## 4. Optimization Loop Checklist

1. Baseline first (save raw `msopprof` outputs & latency across full shape suite).
2. Form **one** falsifiable hypothesis tied to the top bottleneck row above.
3. Implement minimal diff → run precision + `mssanitizer` → re-profile.
4. Keep the change **only** if real-device latency improves without breaking tail/dynamic shapes or numerical tolerance; otherwise revert immediately.
