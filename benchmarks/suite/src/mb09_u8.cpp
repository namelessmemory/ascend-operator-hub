
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
using namespace AscendC;

extern "C" __global__ __aicore__ void mb09b_u8_cast_gather(GM_ADDR src, GM_ADDR dst, GM_ADDR off_gm, uint32_t n_bytes) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> bS8, bF16, bDF16, bD8, bO;
    pipe.InitBuffer(bS8, 8192); pipe.InitBuffer(bF16, 16384);
    pipe.InitBuffer(bDF16, 16384); pipe.InitBuffer(bD8, 8192); pipe.InitBuffer(bO, 32768);
    auto uS8 = bS8.Get<uint8_t>(); auto uF = bF16.Get<half>();
    auto uDF = bDF16.Get<half>(); auto uD8 = bD8.Get<uint8_t>(); auto uO = bO.Get<uint32_t>();
    GlobalTensor<uint8_t> gS, gD; GlobalTensor<uint32_t> gO;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, n_bytes);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, n_bytes);
    gO.SetGlobalBuffer((__gm__ uint32_t*)off_gm, n_bytes);
    DataCopyPad(uS8, gS, DataCopyExtParams{1, n_bytes, 0, 0, 0}, DataCopyPadExtParams<uint8_t>{false,0,0,0});
    DataCopyPad(uO, gO, DataCopyExtParams{1, n_bytes * 4, 0, 0, 0}, DataCopyPadExtParams<uint32_t>{false,0,0,0});
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    Cast(uF, uS8, RoundMode::CAST_NONE, n_bytes);
    PipeBarrier<PIPE_V>();
    Gather(uDF.ReinterpretCast<uint16_t>(), uF.ReinterpretCast<uint16_t>(), uO, 0u, n_bytes);
    PipeBarrier<PIPE_V>();
    Cast(uD8, uDF, RoundMode::CAST_TRUNC, n_bytes);
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD8, DataCopyExtParams{1, n_bytes, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb09b_u8_or_stitch(GM_ADDR src, GM_ADDR dst, uint32_t n_bytes) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> bS, bM, bD, bK;
    pipe.InitBuffer(bS, 8192); pipe.InitBuffer(bM, 8192); pipe.InitBuffer(bD, 8192); pipe.InitBuffer(bK, 8192);
    auto uS = bS.Get<uint16_t>(); auto uM = bM.Get<uint16_t>(); auto uD = bD.Get<uint16_t>(); auto uK = bK.Get<uint16_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, n_bytes);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, n_bytes);
    DataCopyPad(uS.ReinterpretCast<uint8_t>(), gS, DataCopyExtParams{1, n_bytes, 0, 0, 0}, DataCopyPadExtParams<uint8_t>{false,0,0,0});
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    Duplicate(uK, (uint16_t)0x00FF, n_bytes / 2);
    PipeBarrier<PIPE_V>();
    And(uM, uS, uK, n_bytes / 2);
    PipeBarrier<PIPE_V>();
    Or(uD, uM, uS, n_bytes / 2);
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD.ReinterpretCast<uint8_t>(), DataCopyExtParams{1, n_bytes, 0, 0, 0});
}

int main() {
    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS=nullptr, *dD=nullptr, *dO=nullptr;
    aclrtMalloc((void**)&dS, 16384, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, 16384, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dO, 32768, ACL_MEM_MALLOC_HUGE_FIRST);
    uint32_t hOff[8192]; for(uint32_t i=0;i<8192;++i) hOff[i]=i*2;
    aclrtMemcpy(dO, 32768, hOff, 32768, ACL_MEMCPY_HOST_TO_DEVICE);
    for (int i=0;i<16;++i) { mb09b_u8_cast_gather<<<1,nullptr,s>>>(dS, dD, dO, 8192); aclrtSynchronizeStream(s); }
    for (int i=0;i<16;++i) { mb09b_u8_or_stitch<<<1,nullptr,s>>>(dS, dD, 8192); aclrtSynchronizeStream(s); }
    aclrtFree(dS); aclrtFree(dD); aclrtFree(dO); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
