# Profiling, Debugging & Bottleneck Diagnosis Reference

Concise reference for Ascend NPU operator precision checking, safety verification, micro-profiling (`msprof op`), system-level profiling (`msprof` / `msprof-analyze`), and bottleneck attribution.

---

## 1. Toolchain Quick Selection

| Stage | Tool | Scope | Primary Question Answered |
| :--- | :--- | :--- | :--- |
| **Precision** | [`msprobe`](https://gitcode.com/Ascend/msprobe) | Single-op & vLLM/SGLang serving | Where do Tensor / KV Cache values first drift from golden reference? |
| **Safety** | [`mssanitizer`](https://gitcode.com/Ascend/mssanitizer) | Ascend C kernel execution | Are there UB/GM out-of-bounds, unaligned accesses, data races, or sync deadlocks? |
| **Micro-profile** | [`msopprof`](https://gitcode.com/Ascend/msopprof) (`msprof op`) | Single operator (real hardware + Simulator) | Which pipe (`AIC`, `AIV`, `MTE2`, `MTE3`, `Scalar`, `FixPipe`) dominates runtime? Are there UB bank conflicts or bubbles? |
| **System-profile** | [`msprof`](https://gitcode.com/Ascend/msprof) + [`msprof-analyze`](https://gitcode.com/Ascend/msprof-analyze) | Multi-op / multi-card serving & training | Where are host-launch gaps, memory copies, stream bubbles, and HCCL/MC2 communication stalls? |

Standard CANN single-op CLI invocation examples (`msopprof` is the upstream repo/component name; the executable entry point is `msprof op`):

```bash
# Real-device single-op profiling
msprof op --output=./prof_result ./your_operator_executable

# Simulator instruction-level pipeline capture (when targeting a specific SoC)
msprof op simulator --soc-version=<Ascend910B...> --output=./sim_result ./your_operator_executable
# Inspect generated CSV reports, Roofline data, trace.json, or visualize_data.bin in MindStudio Insight.
```

> Always verify exact CLI flags against the installed CANN version (`msprof op --help`), as option names can shift between CANN 8.x and 9.x.

---

## 2. Core Pipeline Units Reported by `msprof op`

- **`AIC` (Cube)**: Matrix multiply-add execution engine.
- **`AIV` (Vector)**: SIMD element-wise, activation, reduction, and dequantization engine.
- **`MTE1`**: Data movement `L1 → L0A / L0B`.
- **`MTE2`**: Data movement `GM (HBM/L2) → L1 / UB` (global loads).
- **`MTE3`**: Data movement `UB / L1 → GM` (global stores).
- **`FixPipe`**: Post-Cube path `L0C → GM / L1` (with optional cast/scale/activation fusion).
- **`Scalar`**: Control flow, loop counters, address calculation, and tiling metadata parsing.

---

## 3. Symptom → Root Cause → Action Matrix

| Observed Symptom | Likely Root Cause | Concrete Action |
| :--- | :--- | :--- |
| **High `MTE2` ratio / compute pipes idle** | Memory-bound; poor L1/UB reuse; missing async overlap | Increase tile reuse in L1/UB; enable double/multi-buffering; coalesce contiguous GM loads; verify 32B/512B alignment & avoid scalarized gather/scatter; tune L2 swizzle/grid order. |
| **High `MTE3` saturation** | Excessive intermediate GM write-backs | Fuse adjacent epilogue/element-wise ops inside UB or FixPipe; enlarge output tile size; eliminate redundant intermediate tensors. |
| **Low `PipeUtilization` + large trace bubbles** | Under-utilized cores, small `blockDim`, or serial sync chains | Increase active core count / balance load across cores; batch more work per kernel; replace unnecessary `PipeBarrier` with targeted `SetFlag` / `WaitFlag` (when not using `TQue`). |
| **High UB Bank Conflict / Bank Group Conflict ratio** | Multiple lanes hitting the same UB memory bank concurrently | Adjust inner stride away from bad powers of two (add padding); use contiguous Ascend C vector APIs; align vector masks (`SetMask`) to hardware vector width. |
| **`AIC` high while `AIV` low (or vice versa)** | Workload imbalance between decoupled Cube and Vector engines | Check AIC/AIV tile balance and 1C2V vs 1C1V pairing; overlap Cube tile $k+1$ with Vector epilogue of tile $k$ (ping-pong pipeline); offload simple casts/scales to FixPipe where supported. |
| **High `Scalar` ratio** | Complex address math or per-element branch loops inside kernel | Precompute tiling & offsets on Host (`op_host`); vectorize masks instead of scalar `if` loops; hoist invariants out of inner loops. |
| **End-to-end slow despite fast single-op** | Host dispatch overhead, frequent small kernels, or HCCL stalls | Fuse small ops; check graph mode / ACLGraph capture; overlap MoE/TP comms with compute (`MC2` / `DeepEP-Ascend` pattern). |
| **Simulator faster/slower than real hardware** | L2 cache effects, HBM contention, or multi-core skew | Treat **real device wall-clock** timing (with warmup & synchronized events) as ground truth over simulator estimates. |

---

## 4. Roofline & Key Diagnostic Signals

| Regime | Typical Hardware Signal | Primary Leverage |
| :--- | :--- | :--- |
| **Compute-bound** | High `AIC` / `AIV` active ratio; operational intensity above Roofline ridge point | Increase effective tile utilization, use native low-bit formats (FP8/MXFP4 on A5), eliminate redundant layout conversions or recomputation. |
| **Memory-bandwidth-bound** | High `MTE2` / `MTE3` active ratio; HBM throughput near peak while compute idles | Operator fusion to drop GM traffic, 512B burst alignment & `>= 16 KB` DMA copies, L2 cache swizzling, weight/KV compression (MLA, W4A16/FP8). |
| **Latency / Queue-bound** | Neither compute nor HBM BW saturated; frequent short `MTE2` or sync stalls | Check outstanding `MTE2` queue entry limits (e.g., 16/AIV on Ascend 950), coalesce loads, switch to 1C2V, reduce per-tile sync overhead. |
| **Real Device vs Simulator Drift** | Simulator misses HBM bank contention, cross-die traffic (910C), or L2 cache warmth | Always compare cold/warm L2 behavior and multi-core skew on target silicon. |
