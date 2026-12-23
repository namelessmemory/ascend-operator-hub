
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
using namespace AscendC;

extern "C" __global__ __aicore__ void mb15_unroll16(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> bA, bB;
    pipe.InitBuffer(bA, 2048); pipe.InitBuffer(bB, 2048);
    auto uA = bA.Get<float>(); auto uB = bB.Get<float>();
    GlobalTensor<float> gS, gD;
    gS.SetGlobalBuffer((__gm__ float*)src, 256);
    gD.SetGlobalBuffer((__gm__ float*)dst, 256);
    DataCopy(uA, gS, 256);
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    #pragma unroll(16)
    for (int i = 0; i < 16; ++i) {
        Adds(uB, uA, (float)(i + 1), 256);
        PipeBarrier<PIPE_V>();
        Muls(uA, uB, 0.999f, 256);
        PipeBarrier<PIPE_V>();
    }
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopy(gD, uA, 256);
}

extern "C" __global__ __aicore__ void mb15_nounroll(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> bA, bB;
    pipe.InitBuffer(bA, 2048); pipe.InitBuffer(bB, 2048);
    auto uA = bA.Get<float>(); auto uB = bB.Get<float>();
    GlobalTensor<float> gS, gD;
    gS.SetGlobalBuffer((__gm__ float*)src, 256);
    gD.SetGlobalBuffer((__gm__ float*)dst, 256);
    DataCopy(uA, gS, 256);
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    #pragma nounroll
    for (int i = 0; i < 16; ++i) {
        Adds(uB, uA, (float)(i + 1), 256);
        PipeBarrier<PIPE_V>();
        Muls(uA, uB, 0.999f, 256);
        PipeBarrier<PIPE_V>();
    }
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopy(gD, uA, 256);
}

#ifndef DEV_ONLY
int main() {
    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS=nullptr, *dD=nullptr;
    aclrtMalloc((void**)&dS, 4096, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, 4096, ACL_MEM_MALLOC_HUGE_FIRST);
    // ABBA
    for (int i=0;i<16;++i) { mb15_nounroll<<<1,nullptr,s>>>(dS, dD); aclrtSynchronizeStream(s); }
    for (int i=0;i<16;++i) { mb15_unroll16<<<1,nullptr,s>>>(dS, dD); aclrtSynchronizeStream(s); }
    for (int i=0;i<16;++i) { mb15_unroll16<<<1,nullptr,s>>>(dS, dD); aclrtSynchronizeStream(s); }
    for (int i=0;i<16;++i) { mb15_nounroll<<<1,nullptr,s>>>(dS, dD); aclrtSynchronizeStream(s); }
    aclrtFree(dS); aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
#endif
