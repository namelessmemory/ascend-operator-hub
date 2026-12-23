
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
#include <cstdlib>
using namespace AscendC;

extern "C" __global__ __aicore__ void mb17_whole_reduce_max_fp32(GM_ADDR src, GM_ADDR dst, uint32_t L) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> bS, bP, bD;
    pipe.InitBuffer(bS, 16384); pipe.InitBuffer(bP, 2048); pipe.InitBuffer(bD, 256);
    auto uS = bS.Get<float>(); auto uP = bP.Get<float>(); auto uD = bD.Get<float>();
    GlobalTensor<float> gS, gD;
    gS.SetGlobalBuffer((__gm__ float*)src, L);
    gD.SetGlobalBuffer((__gm__ float*)dst, 8);
    DataCopyPad(uS, gS, DataCopyExtParams{1, L * 4, 0, 0, 0}, DataCopyPadExtParams<float>{false,0,0,0});
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    if (L <= 64) {
        WholeReduceMax<float>(uD, uS, (int32_t)L, 1, 1, 1, 8, ReduceOrder::ORDER_ONLY_VALUE);
    } else {
        uint32_t reps = L / 64; // <= 64
        WholeReduceMax<float>(uP, uS, 64, (int32_t)reps, 1, 1, 8, ReduceOrder::ORDER_ONLY_VALUE);
        PipeBarrier<PIPE_V>();
        WholeReduceMax<float>(uD, uP, (int32_t)reps, 1, 1, 1, 8, ReduceOrder::ORDER_ONLY_VALUE);
    }
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD, DataCopyExtParams{1, 4, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb17_block_reduce_sum_fp32(GM_ADDR src, GM_ADDR dst, uint32_t L) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> bS, bP, bD;
    pipe.InitBuffer(bS, 16384); pipe.InitBuffer(bP, 4096); pipe.InitBuffer(bD, 256);
    auto uS = bS.Get<float>(); auto uP = bP.Get<float>(); auto uD = bD.Get<float>();
    GlobalTensor<float> gS, gD;
    gS.SetGlobalBuffer((__gm__ float*)src, L);
    gD.SetGlobalBuffer((__gm__ float*)dst, 8);
    DataCopyPad(uS, gS, DataCopyExtParams{1, L * 4, 0, 0, 0}, DataCopyPadExtParams<float>{false,0,0,0});
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    if (L <= 64) {
        uint32_t nb = (L + 7u) / 8u;
        BlockReduceSum<float>(uP, uS, 1, (int32_t)L, 1, 1, 8);
        PipeBarrier<PIPE_V>();
        WholeReduceSum<float>(uD, uP, (int32_t)nb, 1, 1, 1, 8);
    } else {
        uint32_t reps = L / 64; // <= 64, produces reps * 8 partial sums
        BlockReduceSum<float>(uP, uS, (int32_t)reps, 64, 1, 1, 8);
        PipeBarrier<PIPE_V>();
        uint32_t rem = reps * 8;
        if (rem <= 64) {
            WholeReduceSum<float>(uD, uP, (int32_t)rem, 1, 1, 1, 8);
        } else {
            uint32_t reps2 = rem / 64; // <= 8
            WholeReduceSum<float>(uP[512], uP, 64, (int32_t)reps2, 1, 1, 8);
            PipeBarrier<PIPE_V>();
            WholeReduceSum<float>(uD, uP[512], (int32_t)reps2, 1, 1, 1, 8);
        }
    }
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD, DataCopyExtParams{1, 4, 0, 0, 0});
}

int main(int argc, char** argv) {
    uint32_t L = (argc > 1) ? (uint32_t)atoi(argv[1]) : 1024;
    aclInit(nullptr); aclrtSetDevice(0); aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dSMax=nullptr, *dSSum=nullptr, *dD=nullptr;
    aclrtMalloc((void**)&dSMax, 16384, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dSSum, 16384, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, 256, ACL_MEM_MALLOC_HUGE_FIRST);
    float hMax[4096], hSum[4096];
    for (uint32_t i=0;i<L;++i) { hMax[i] = (float)(i + 1); hSum[i] = 1.0f; }
    aclrtMemcpy(dSMax, L * 4, hMax, L * 4, ACL_MEMCPY_HOST_TO_DEVICE);
    aclrtMemcpy(dSSum, L * 4, hSum, L * 4, ACL_MEMCPY_HOST_TO_DEVICE);
    float om = 0.0f, os_v = 0.0f;
    for (int i=0;i<16;++i) { mb17_whole_reduce_max_fp32<<<1,nullptr,s>>>(dSMax, dD, L); aclrtSynchronizeStream(s); }
    aclrtMemcpy(&om, 4, dD, 4, ACL_MEMCPY_DEVICE_TO_HOST);
    for (int i=0;i<16;++i) { mb17_block_reduce_sum_fp32<<<1,nullptr,s>>>(dSSum, dD, L); aclrtSynchronizeStream(s); }
    aclrtMemcpy(&os_v, 4, dD, 4, ACL_MEMCPY_DEVICE_TO_HOST);
    printf("MB17X L=%u wmax=%.2f bsum=%.2f\n", L, om, os_v);
    aclrtFree(dSMax); aclrtFree(dSSum); aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
