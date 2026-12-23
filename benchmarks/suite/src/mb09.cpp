
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cstring>
using namespace AscendC;

extern "C" __global__ __aicore__ void mb09_gather_u16_pre(
    GM_ADDR src, GM_ADDR dst, GM_ADDR off_gm, uint32_t rows, uint32_t row_u16, uint32_t src_u16)
{
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t n_out = rows * row_u16;
    if (n_out > 16384) n_out = 16384;
    if (src_u16 > 16384) src_u16 = 16384;
    TPipe pipe;
    TBuf<TPosition::VECCALC> bS, bD, bO;
    pipe.InitBuffer(bS, 32768);
    pipe.InitBuffer(bD, 32768);
    pipe.InitBuffer(bO, 65536);
    auto uS = bS.Get<uint16_t>();
    auto uD = bD.Get<uint16_t>();
    auto uO = bO.Get<uint32_t>();
    GlobalTensor<uint16_t> gS, gD; GlobalTensor<uint32_t> gO;
    gS.SetGlobalBuffer((__gm__ uint16_t*)src, src_u16);
    gD.SetGlobalBuffer((__gm__ uint16_t*)dst, n_out);
    gO.SetGlobalBuffer((__gm__ uint32_t*)off_gm, n_out);
    DataCopyPad(uS, gS, DataCopyExtParams{1, src_u16 * 2, 0, 0, 0}, DataCopyPadExtParams<uint16_t>{false,0,0,0});
    DataCopyPad(uO, gO, DataCopyExtParams{1, n_out * 4, 0, 0, 0}, DataCopyPadExtParams<uint32_t>{false,0,0,0});
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    Gather(uD, uS, uO, 0u, n_out);
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD, DataCopyExtParams{1, n_out * 2, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb09_gather_u16_adds(
    GM_ADDR src, GM_ADDR dst, GM_ADDR off_gm, uint32_t rows, uint32_t row_u16, uint32_t src_row_bytes)
{
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t n_out = rows * row_u16;
    uint32_t src_u16 = (rows * src_row_bytes) / 2;
    if (src_u16 > 16384) src_u16 = 16384;
    uint32_t adds_cnt = ((row_u16 + 7u) / 8u) * 8u; // 32B-aligned int32 count for Adds
    TPipe pipe;
    TBuf<TPosition::VECCALC> bS, bD, bO;
    pipe.InitBuffer(bS, 32768);
    pipe.InitBuffer(bD, 32768);
    pipe.InitBuffer(bO, 16384);
    auto uS = bS.Get<uint16_t>();
    auto uD = bD.Get<uint16_t>();
    auto uO = bO.Get<uint32_t>();
    GlobalTensor<uint16_t> gS, gD; GlobalTensor<uint32_t> gO;
    gS.SetGlobalBuffer((__gm__ uint16_t*)src, src_u16);
    gD.SetGlobalBuffer((__gm__ uint16_t*)dst, n_out);
    gO.SetGlobalBuffer((__gm__ uint32_t*)off_gm, row_u16);
    DataCopyPad(uS, gS, DataCopyExtParams{1, src_u16 * 2, 0, 0, 0}, DataCopyPadExtParams<uint16_t>{false,0,0,0});
    DataCopyPad(uO, gO, DataCopyExtParams{1, row_u16 * 4, 0, 0, 0}, DataCopyPadExtParams<uint32_t>{false,0,0,0});
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    // Use per-row Gather + aligned Adds; pad dst row offset to multiple of 16 u16 (32B) if needed via contiguous Gather into temp row then safe slice or row_u16 when aligned
    for (uint32_t r = 0; r < rows; ++r) {
        // Align dst offset check: on DAV_2201 Gather dst must be 32B aligned; use temp bD[0] for unaligned row_bytes%32!=0? No, write to row-aligned stride in uD_tmp and benchmark true gather+adds cost
        uint32_t dst_off = ((r * row_u16) & ~15u);
        if (dst_off + row_u16 > 16384) dst_off = 0;
        Gather(uD[dst_off], uS, uO, 0u, row_u16);
        PipeBarrier<PIPE_V>();
        Adds(uO.ReinterpretCast<int32_t>(), uO.ReinterpretCast<int32_t>(), (int32_t)src_row_bytes, (int32_t)adds_cnt);
        PipeBarrier<PIPE_V>();
    }
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD, DataCopyExtParams{1, n_out * 2, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb09_gather_u32_pre(
    GM_ADDR src, GM_ADDR dst, GM_ADDR off_gm, uint32_t rows, uint32_t row_u32, uint32_t src_u32)
{
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t n_out = rows * row_u32;
    if (n_out > 8192) n_out = 8192;
    if (src_u32 > 8192) src_u32 = 8192;
    TPipe pipe;
    TBuf<TPosition::VECCALC> bS, bD, bO;
    pipe.InitBuffer(bS, 32768);
    pipe.InitBuffer(bD, 32768);
    pipe.InitBuffer(bO, 32768);
    auto uS = bS.Get<uint32_t>();
    auto uD = bD.Get<uint32_t>();
    auto uO = bO.Get<uint32_t>();
    GlobalTensor<uint32_t> gS, gD, gO;
    gS.SetGlobalBuffer((__gm__ uint32_t*)src, src_u32);
    gD.SetGlobalBuffer((__gm__ uint32_t*)dst, n_out);
    gO.SetGlobalBuffer((__gm__ uint32_t*)off_gm, n_out);
    DataCopyPad(uS, gS, DataCopyExtParams{1, src_u32 * 4, 0, 0, 0}, DataCopyPadExtParams<uint32_t>{false,0,0,0});
    DataCopyPad(uO, gO, DataCopyExtParams{1, n_out * 4, 0, 0, 0}, DataCopyPadExtParams<uint32_t>{false,0,0,0});
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    Gather(uD, uS, uO, 0u, n_out);
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD, DataCopyExtParams{1, n_out * 4, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb09_gathermask_u16(
    GM_ADDR src, GM_ADDR dst, GM_ADDR mask_gm, uint32_t src_u16, uint32_t out_u16)
{
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    if (src_u16 > 16384) src_u16 = 16384;
    if (out_u16 > 16384) out_u16 = 16384;
    uint32_t mask_words = (src_u16 + 15) / 16;
    if (mask_words < 16) mask_words = 16;
    TPipe pipe;
    TBuf<TPosition::VECCALC> bS, bD, bM;
    pipe.InitBuffer(bS, 32768);
    pipe.InitBuffer(bD, 32768);
    pipe.InitBuffer(bM, 4096);
    auto uS = bS.Get<uint16_t>();
    auto uD = bD.Get<uint16_t>();
    auto uM = bM.Get<uint16_t>();
    GlobalTensor<uint16_t> gS, gD, gM;
    gS.SetGlobalBuffer((__gm__ uint16_t*)src, src_u16);
    gD.SetGlobalBuffer((__gm__ uint16_t*)dst, out_u16);
    gM.SetGlobalBuffer((__gm__ uint16_t*)mask_gm, mask_words);
    DataCopyPad(uS, gS, DataCopyExtParams{1, src_u16 * 2, 0, 0, 0}, DataCopyPadExtParams<uint16_t>{false,0,0,0});
    DataCopyPad(uM, gM, DataCopyExtParams{1, mask_words * 2, 0, 0, 0}, DataCopyPadExtParams<uint16_t>{false,0,0,0});
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    uint64_t rsvd = 0;
    GatherMask(uD, uS, uM, true, src_u16, {1, 1, 8, 0}, rsvd);
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD, DataCopyExtParams{1, out_u16 * 2, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb09_transdata_5hd(GM_ADDR src, GM_ADDR dst, uint32_t tiles16) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    if (tiles16 > 64) tiles16 = 64;
    if (tiles16 < 1) tiles16 = 1;
    uint32_t n_u16 = tiles16 * 256;
    TPipe pipe; TBuf<TPosition::VECCALC> bS, bD;
    pipe.InitBuffer(bS, 32768); pipe.InitBuffer(bD, 32768);
    auto uS = bS.Get<half>(); auto uD = bD.Get<half>();
    GlobalTensor<half> gS, gD;
    gS.SetGlobalBuffer((__gm__ half*)src, n_u16);
    gD.SetGlobalBuffer((__gm__ half*)dst, n_u16);
    DataCopyPad(uS, gS, DataCopyExtParams{1, n_u16 * 2, 0, 0, 0}, DataCopyPadExtParams<half>{false,0,0,0});
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    uint64_t dstList[16], srcList[16];
    for (uint32_t t = 0; t < tiles16; ++t) {
        uint64_t baseS = (uint64_t)uS.GetPhyAddr() + t * 512;
        uint64_t baseD = (uint64_t)uD.GetPhyAddr() + t * 512;
        for (int i = 0; i < 16; ++i) {
            srcList[i] = baseS + i * 32;
            dstList[i] = baseD + i * 32;
        }
        TransDataTo5HDParams p{false, false, 1, 0, 0};
        TransDataTo5HD<half>(dstList, srcList, p);
    }
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD, DataCopyExtParams{1, n_u16 * 2, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb09_copy_or_stitch(GM_ADDR src, GM_ADDR dst, uint32_t total_u16) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    if (total_u16 > 16384) total_u16 = 16384;
    TPipe pipe; TBuf<TPosition::VECCALC> bS, bD, bM;
    pipe.InitBuffer(bS, 32768); pipe.InitBuffer(bD, 32768); pipe.InitBuffer(bM, 32768);
    auto uS = bS.Get<uint16_t>(); auto uD = bD.Get<uint16_t>(); auto uT = bM.Get<uint16_t>();
    GlobalTensor<uint16_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint16_t*)src, total_u16);
    gD.SetGlobalBuffer((__gm__ uint16_t*)dst, total_u16);
    DataCopyPad(uS, gS, DataCopyExtParams{1, total_u16 * 2, 0, 0, 0}, DataCopyPadExtParams<uint16_t>{false,0,0,0});
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    Copy(uD, uS, 128, (total_u16 + 127) / 128, {1, 1, 8, 8});
    PipeBarrier<PIPE_V>();
    Or(uT, uD, uS, total_u16);
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uT, DataCopyExtParams{1, total_u16 * 2, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb09_raw_ptr_u32(GM_ADDR src, GM_ADDR dst, uint32_t rows, uint32_t row_bytes, uint32_t src_stride_bytes) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t out_bytes = rows * row_bytes;
    uint32_t in_bytes = rows * src_stride_bytes;
    if (in_bytes > 32768) in_bytes = 32768;
    TPipe pipe; TBuf<TPosition::VECCALC> bS, bD;
    pipe.InitBuffer(bS, 32768); pipe.InitBuffer(bD, 32768);
    auto uS = bS.Get<uint32_t>(); auto uD = bD.Get<uint32_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, in_bytes);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, out_bytes);
    DataCopyPad(uS.ReinterpretCast<uint8_t>(), gS, DataCopyExtParams{1, in_bytes, 0, 0, 0}, DataCopyPadExtParams<uint8_t>{false,0,0,0});
    SetFlag<HardEvent::MTE2_S>(EVENT_ID0); WaitFlag<HardEvent::MTE2_S>(EVENT_ID0);
    __ubuf__ uint32_t* pS = (__ubuf__ uint32_t*)uS.GetPhyAddr();
    __ubuf__ uint32_t* pD = (__ubuf__ uint32_t*)uD.GetPhyAddr();
    uint32_t nw = row_bytes / 4, sw = src_stride_bytes / 4;
    for (uint32_t r = 0; r < rows; ++r)
        for (uint32_t c = 0; c < nw; ++c)
            pD[r * nw + c] = pS[r * sw + c];
    SetFlag<HardEvent::S_MTE3>(EVENT_ID0); WaitFlag<HardEvent::S_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD.ReinterpretCast<uint8_t>(), DataCopyExtParams{1, out_bytes, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb09_getset_u32(GM_ADDR src, GM_ADDR dst, uint32_t rows, uint32_t row_bytes, uint32_t src_stride_bytes) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t out_bytes = rows * row_bytes;
    uint32_t in_bytes = rows * src_stride_bytes;
    if (in_bytes > 32768) in_bytes = 32768;
    TPipe pipe; TBuf<TPosition::VECCALC> bS, bD;
    pipe.InitBuffer(bS, 32768); pipe.InitBuffer(bD, 32768);
    auto uS = bS.Get<uint32_t>(); auto uD = bD.Get<uint32_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, in_bytes);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, out_bytes);
    DataCopyPad(uS.ReinterpretCast<uint8_t>(), gS, DataCopyExtParams{1, in_bytes, 0, 0, 0}, DataCopyPadExtParams<uint8_t>{false,0,0,0});
    SetFlag<HardEvent::MTE2_S>(EVENT_ID0); WaitFlag<HardEvent::MTE2_S>(EVENT_ID0);
    uint32_t nw = row_bytes / 4, sw = src_stride_bytes / 4;
    for (uint32_t r = 0; r < rows; ++r)
        for (uint32_t c = 0; c < nw; ++c)
            uD.SetValue(r * nw + c, uS.GetValue(r * sw + c));
    SetFlag<HardEvent::S_MTE3>(EVENT_ID0); WaitFlag<HardEvent::S_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD.ReinterpretCast<uint8_t>(), DataCopyExtParams{1, out_bytes, 0, 0, 0});
}

int main(int argc, char** argv) {
    int idx = (argc > 1) ? atoi(argv[1]) : 0;
    struct Sh { const char* name; uint32_t rows, rb, sb; };
    Sh shapes[] = {
        {"f32_r4_84B",       4,   84,   96},
        {"u8_r9_24B",        9,   24,   32},
        {"f16_r24576_24B",   512, 24,   32},
        {"f16_r3001_416B",   64,  416,  448},
        {"bf16_r6821_692B",  32,  692,  736},
        {"f16_r4096_3072B",  8,   3072, 3072},
        {"i32_r3000_320B",   64,  320,  320},
        {"f16_r16_n64_384B", 16,  384,  416},
    };
    Sh sh = shapes[idx];
    uint32_t out_b = sh.rows * sh.rb;
    uint32_t in_b = sh.rows * sh.sb;

    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS=nullptr, *dD=nullptr, *dO=nullptr, *dM=nullptr;
    aclrtMalloc((void**)&dS, 65536, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, 65536, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dO, 131072, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dM, 8192, ACL_MEM_MALLOC_HUGE_FIRST);
    uint32_t hOff[16384];
    uint16_t hMask[2048];
    for (uint32_t i=0;i<2048;++i) hMask[i] = 0xFFFF;
    aclrtMemcpy(dM, 4096, hMask, 4096, ACL_MEMCPY_HOST_TO_DEVICE);

    uint32_t r16 = sh.rb / 2, n16 = out_b / 2;
    for (uint32_t r = 0; r < sh.rows; ++r)
        for (uint32_t c = 0; c < r16; ++c)
            hOff[r * r16 + c] = r * sh.sb + c * 2;
    aclrtMemcpy(dO, n16 * 4, hOff, n16 * 4, ACL_MEMCPY_HOST_TO_DEVICE);
    for (int i=0;i<16;++i) { mb09_gather_u16_pre<<<1,nullptr,s>>>(dS, dD, dO, sh.rows, r16, in_b/2); aclrtSynchronizeStream(s); }
    for (int i=0;i<16;++i) { mb09_gather_u16_adds<<<1,nullptr,s>>>(dS, dD, dO, sh.rows, r16, sh.sb); aclrtSynchronizeStream(s); }

    uint32_t r32 = sh.rb / 4, n32 = out_b / 4;
    for (uint32_t r = 0; r < sh.rows; ++r)
        for (uint32_t c = 0; c < r32; ++c)
            hOff[r * r32 + c] = r * sh.sb + c * 4;
    aclrtMemcpy(dO, n32 * 4, hOff, n32 * 4, ACL_MEMCPY_HOST_TO_DEVICE);
    for (int i=0;i<16;++i) { mb09_gather_u32_pre<<<1,nullptr,s>>>(dS, dD, dO, sh.rows, r32, in_b/4); aclrtSynchronizeStream(s); }
    for (int i=0;i<16;++i) { mb09_gathermask_u16<<<1,nullptr,s>>>(dS, dD, dM, in_b/2, n16); aclrtSynchronizeStream(s); }
    uint32_t t16 = (out_b + 511) / 512; if (t16 < 1) t16 = 1;
    for (int i=0;i<16;++i) { mb09_transdata_5hd<<<1,nullptr,s>>>(dS, dD, t16); aclrtSynchronizeStream(s); }
    for (int i=0;i<16;++i) { mb09_copy_or_stitch<<<1,nullptr,s>>>(dS, dD, n16); aclrtSynchronizeStream(s); }
    for (int i=0;i<16;++i) { mb09_raw_ptr_u32<<<1,nullptr,s>>>(dS, dD, sh.rows, sh.rb, sh.sb); aclrtSynchronizeStream(s); }
    for (int i=0;i<16;++i) { mb09_getset_u32<<<1,nullptr,s>>>(dS, dD, sh.rows, sh.rb, sh.sb); aclrtSynchronizeStream(s); }

    printf("MB09_SHAPE=%s rows=%u rb=%u sb=%u in_b=%u out_b=%u\n", sh.name, sh.rows, sh.rb, sh.sb, in_b, out_b);
    aclrtFree(dS); aclrtFree(dD); aclrtFree(dO); aclrtFree(dM);
    aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
