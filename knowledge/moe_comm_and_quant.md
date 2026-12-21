# MoE Communication Overlap & Low-Bit Quantization Reference

Concise technical reference for Mixture-of-Experts (MoE) Expert Parallelism (EP) communication/compute overlap and low-bit quantization (`W4A16`, `W8A8`, `FP8`, `HiF8`, `MXFP8`, `MXFP4`) across Ascend generations.

---

## 1. MoE Expert Parallelism (EP) Comm–Compute Overlap

Core bottleneck: `dispatch` (all-to-all scatter by routing indices) and `combine` (all-to-all gather + local reduction) dominate MoE step time when exposed serially.

- **Two operating regimes**:
  - **Decode (small batch)**: Latency-bound by issue overhead, barrier synchronization, and small-packet transfers.
  - **Prefill / Training (large batch)**: Bandwidth-bound by fabric payload throughput; `combine` incurs extra local reduction overhead and HBM contention against RDMA/URMA writes.
- **Optimization patterns**:
  - **Low-precision dispatch**: Quantize tokens (e.g., FP8 with row-major scales) before `dispatch` to cut link traffic; combine in higher precision (`BF16`) to protect accuracy.
  - **Deferred epilogues & token chunking**: Split tokens into pipeline chunks so communication of chunk $k+1$ overlaps with MoE Grouped GEMM of chunk $k$ (conceptually aligned with DeepSeek-V3 DualPipe).

### Generation-Specific Communication Stacks

| Generation | Stack & Primitives | Key Boundary |
| :--- | :--- | :--- |
| **`910B` / `Atlas-A2` / `Atlas-A3`** | `cann/hcomm` / `HCCL` + **`MC2`** (fused Matmul + AllGather/ReduceScatter/AlltoAll) in `vllm-ascend` & `ops-transformer` | On Atlas A3 (`CloudMatrix384`, `arxiv:2506.12708`), exploit dual-die locality and SuperPoD interconnect bandwidth. |
| **`Ascend-950` / `Atlas-A5`** (CANN 9.2+) | `deepseek-ai/DeepEP-Ascend` built on `HCOMM` + **`UBMEM`** + **`URMA`** (scale-up `UBC_CTP/URMA`, cross-domain `UB_RTP`), compiled via `DeepJIT` | Hard isolation: requires Ascend 950 HDK/firmware and UnifiedBus channels; **not applicable to 910B/A2/A3**. |

---

## 2. Low-Bit Quantization Reference

### Hardware Generation Support Boundary

| Target SoC | Dominant Quantization Schemes | Execution Characteristics |
| :--- | :--- | :--- |
| **`910B` / `Atlas-A2` / `Atlas-A3`** | `W4A16`, `W8A8`, software-assisted `FP8` / `MXFP4` paths (`cann/ops-nn`, `vllm-ascend`) | Packed low-bit weights are fetched from HBM and dequantized on chip before Cube MAD. Small-$M$ decode is HBM-bandwidth bound; naive AIV dequantization can starve Cube (`arxiv:2601.16536`). |
| **`Ascend-950` / `Atlas-A5`** | Native **`FP8` / `HiF8` / `MXFP8` / `MXFP4` / `HiF4`** (`DeepGEMM-Ascend`, `FlashMLA`) | Hardware-native low-precision MAD (~1 PFLOPS FP8-class, ~2 PFLOPS MXFP4-class ref), eliminating BF16 unpack overhead on supported paths. |

### Common Implementation Constraints

- **Group / block scaling granularity**: Fine-grained block/channel scaling (e.g., group size `128`, row-major scales for FP8 dispatch) preserves accuracy for MoE and LLM weights without blowing up scale metadata traffic.
- **Alignment of packed weights & scales**: Packed 4-bit weights (`2` elements/byte) and scale/zero-point vectors must still satisfy **32B DMA alignment** (and 512B HBM burst alignment for bandwidth-bound decode). Misaligned scale broadcasts stall AIV pipelines.
- **Dequantization fusion**: Keep dequantization fused directly ahead of `L1`/`L0` staging or in ping-pong `1C2V` pipelines—writing dequantized FP16/BF16 weights back to GM defeats quantization memory savings.
- **Accumulation & verification**: Keep GEMM accumulators, norms, and Softmax in `FP32`; inspect outlier saturation and `NaN`/`Inf` propagation across representative dynamic ranges via `msprobe`.

---

## 3. Primary Source Pointers

- **MoE & Comm (A2/A3)**: `cann/hcomm`, `cann/ops-transformer`, `vllm-project/vllm-ascend`, `CloudMatrix384` (`arxiv:2506.12708`)
- **MoE & Comm (A5 / CANN 9.2+ only)**: `deepseek-ai/DeepEP-Ascend`, `deepseek-ai/DeepJIT`
- **Quantization**: `cann/ops-nn`, `W4A16 on Ascend` (`arxiv:2601.16536`), `DeepSeek-V3 Technical Report` (`arxiv:2412.19437`)
- **Cross-platform algorithm ref (`methodology-ref`)**: `deepseek-ai/DeepEP` (NVIDIA version)
