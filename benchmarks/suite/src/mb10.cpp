
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
using namespace AscendC;

extern "C" __global__ __aicore__ void mb10_gather_u16(GM_ADDR src, GM_ADDR dst, uint32_t stride_b) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    constexpr uint32_t ROWS = 16, ROW_B = 512;
    TPipe pipe; TBuf<TPosition::VECCALC> bS, bD, bO;
    pipe.InitBuffer(bS, 98304); pipe.InitBuffer(bD, 16384); pipe.InitBuffer(bO, 32768);
    auto uS = bS.Get<uint16_t>(); auto uD = bD.Get<uint16_t>(); auto uO = bO.Get<uint32_t>();
    GlobalTensor<uint16_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint16_t*)src, 4096);
    gD.SetGlobalBuffer((__gm__ uint16_t*)dst, ROWS * (ROW_B / 2));
    for (uint32_t r = 0; r < ROWS; ++r)
        for (uint32_t c = 0; c < ROW_B / 2; ++c)
            uO.SetValue(r * (ROW_B / 2) + c, r * stride_b + c * 2);
    SetFlag<HardEvent::S_V>(EVENT_ID0); WaitFlag<HardEvent::S_V>(EVENT_ID0);
    for (int rep = 0; rep < 32; ++rep) {
        Gather(uD, uS, uO, 0u, ROWS * (ROW_B / 2));
        PipeBarrier<PIPE_V>();
    }
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD, DataCopyExtParams{1, ROWS * ROW_B, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb10_gather_u32(GM_ADDR src, GM_ADDR dst, uint32_t stride_b) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    constexpr uint32_t ROWS = 16, ROW_B = 512;
    TPipe pipe; TBuf<TPosition::VECCALC> bS, bD, bO;
    pipe.InitBuffer(bS, 98304); pipe.InitBuffer(bD, 16384); pipe.InitBuffer(bO, 16384);
    auto uS = bS.Get<uint32_t>(); auto uD = bD.Get<uint32_t>(); auto uO = bO.Get<uint32_t>();
    GlobalTensor<uint32_t> gD;
    gD.SetGlobalBuffer((__gm__ uint32_t*)dst, ROWS * (ROW_B / 4));
    for (uint32_t r = 0; r < ROWS; ++r)
        for (uint32_t c = 0; c < ROW_B / 4; ++c)
            uO.SetValue(r * (ROW_B / 4) + c, r * stride_b + c * 4);
    SetFlag<HardEvent::S_V>(EVENT_ID0); WaitFlag<HardEvent::S_V>(EVENT_ID0);
    for (int rep = 0; rep < 32; ++rep) {
        Gather(uD, uS, uO, 0u, ROWS * (ROW_B / 4));
        PipeBarrier<PIPE_V>();
    }
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD, DataCopyExtParams{1, ROWS * ROW_B, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb10_copy(GM_ADDR src, GM_ADDR dst, uint32_t stride_b) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    constexpr uint32_t ROWS = 16, ROW_B = 512;
    TPipe pipe; TBuf<TPosition::VECCALC> bS, bD;
    pipe.InitBuffer(bS, 98304); pipe.InitBuffer(bD, 16384);
    auto uS = bS.Get<uint16_t>(); auto uD = bD.Get<uint16_t>();
    GlobalTensor<uint16_t> gD;
    gD.SetGlobalBuffer((__gm__ uint16_t*)dst, ROWS * (ROW_B / 2));
    uint8_t sBlk = (uint8_t)((stride_b / 32) > 255 ? 255 : (stride_b / 32));
    for (int rep = 0; rep < 32; ++rep) {
        Copy(uD, uS, 128, ROWS, {1, 1, 8, sBlk});
        PipeBarrier<PIPE_V>();
    }
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD, DataCopyExtParams{1, ROWS * ROW_B, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb10_trans5hd(GM_ADDR src, GM_ADDR dst, uint32_t stride_b) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> bS, bD;
    pipe.InitBuffer(bS, 98304); pipe.InitBuffer(bD, 16384);
    auto uS = bS.Get<half>(); auto uD = bD.Get<half>();
    GlobalTensor<half> gD; gD.SetGlobalBuffer((__gm__ half*)dst, 256);
    uint64_t srcList[16], dstList[16];
    uint64_t sBase = (uint64_t)uS.GetPhyAddr();
    uint64_t dBase = (uint64_t)uD.GetPhyAddr();
    for (int i = 0; i < 16; ++i) { srcList[i] = sBase + i * stride_b; dstList[i] = dBase + i * 32; }
    for (int rep = 0; rep < 64; ++rep) {
        TransDataTo5HD<half>(dstList, srcList, TransDataTo5HDParams{false, false, 1, 0, 0});
        PipeBarrier<PIPE_V>();
    }
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD, DataCopyExtParams{1, 512, 0, 0, 0});
}

int main() {
    const uint32_t mults[] = {16, 17, 32, 33, 64, 65, 128, 129};
    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS=nullptr, *dD=nullptr;
    aclrtMalloc((void**)&dS, 131072, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, 131072, ACL_MEM_MALLOC_HUGE_FIRST);
    for (uint32_t m : mults) {
        uint32_t sb = m * 32;
        for (int i=0;i<16;++i) { mb10_gather_u16<<<1,nullptr,s>>>(dS, dD, sb); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb10_gather_u32<<<1,nullptr,s>>>(dS, dD, sb); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb10_copy<<<1,nullptr,s>>>(dS, dD, sb); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb10_trans5hd<<<1,nullptr,s>>>(dS, dD, sb); aclrtSynchronizeStream(s); }
    }
    aclrtFree(dS); aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
