
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cmath>
using namespace AscendC;

extern "C" __global__ __aicore__ void mb17_reduce_fp32(GM_ADDR src, GM_ADDR dst, uint32_t L) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> bS, bD, bW;
    pipe.InitBuffer(bS, 65536); pipe.InitBuffer(bD, 256); pipe.InitBuffer(bW, 8192);
    auto uS = bS.Get<float>(); auto uD = bD.Get<float>(); auto uW = bW.Get<float>();
    GlobalTensor<float> gS, gD;
    gS.SetGlobalBuffer((__gm__ float*)src, L);
    gD.SetGlobalBuffer((__gm__ float*)dst, 8);
    DataCopyPad(uS, gS, DataCopyExtParams{1, L * 4, 0, 0, 0}, DataCopyPadExtParams<float>{false,0,0,0});
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    ReduceSum<float>(uD, uS, uW, (int32_t)L);
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD, DataCopyExtParams{1, 4, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb17_reduce_fp16(GM_ADDR src, GM_ADDR dst, uint32_t L) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> bS, bD, bW;
    pipe.InitBuffer(bS, 32768); pipe.InitBuffer(bD, 256); pipe.InitBuffer(bW, 8192);
    auto uS = bS.Get<half>(); auto uD = bD.Get<half>(); auto uW = bW.Get<half>();
    GlobalTensor<half> gS, gD;
    gS.SetGlobalBuffer((__gm__ half*)src, L);
    gD.SetGlobalBuffer((__gm__ half*)dst, 16);
    DataCopyPad(uS, gS, DataCopyExtParams{1, L * 2, 0, 0, 0}, DataCopyPadExtParams<half>{false,0,0,0});
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    ReduceSum<half>(uD, uS, uW, (int32_t)L);
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD, DataCopyExtParams{1, 2, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb17_cast_fp16_fp32_reduce(GM_ADDR src, GM_ADDR dst, uint32_t L) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> bS16, bF32, bD, bW;
    pipe.InitBuffer(bS16, 32768); pipe.InitBuffer(bF32, 65536); pipe.InitBuffer(bD, 256); pipe.InitBuffer(bW, 8192);
    auto uS16 = bS16.Get<half>(); auto uF32 = bF32.Get<float>(); auto uD = bD.Get<float>(); auto uW = bW.Get<float>();
    GlobalTensor<half> gS; GlobalTensor<float> gD;
    gS.SetGlobalBuffer((__gm__ half*)src, L);
    gD.SetGlobalBuffer((__gm__ float*)dst, 8);
    DataCopyPad(uS16, gS, DataCopyExtParams{1, L * 2, 0, 0, 0}, DataCopyPadExtParams<half>{false,0,0,0});
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    Cast(uF32, uS16, RoundMode::CAST_NONE, (int32_t)L);
    PipeBarrier<PIPE_V>();
    ReduceSum<float>(uD, uF32, uW, (int32_t)L);
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD, DataCopyExtParams{1, 4, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb17_whole_reduce_fp32(GM_ADDR src, GM_ADDR dst, uint32_t L) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> bS, bP, bD;
    pipe.InitBuffer(bS, 65536); pipe.InitBuffer(bP, 2048); pipe.InitBuffer(bD, 256);
    auto uS = bS.Get<float>(); auto uP = bP.Get<float>(); auto uD = bD.Get<float>();
    GlobalTensor<float> gS, gD;
    gS.SetGlobalBuffer((__gm__ float*)src, L);
    gD.SetGlobalBuffer((__gm__ float*)dst, 8);
    DataCopyPad(uS, gS, DataCopyExtParams{1, L * 4, 0, 0, 0}, DataCopyPadExtParams<float>{false,0,0,0});
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    if (L <= 64) {
        WholeReduceSum<float>(uD, uS, (int32_t)L, 1, 1, 1, 8);
    } else {
        uint32_t reps = L / 64;
        WholeReduceSum<float>(uP, uS, 64, (int32_t)reps, 1, 1, 8);
        PipeBarrier<PIPE_V>();
        if (reps <= 64) {
            WholeReduceSum<float>(uD, uP, (int32_t)reps, 1, 1, 1, 8);
        } else {
            uint32_t reps2 = reps / 64; // for L=16384 -> reps=256 -> reps2=4
            WholeReduceSum<float>(uP[256], uP, 64, (int32_t)reps2, 1, 1, 8);
            PipeBarrier<PIPE_V>();
            WholeReduceSum<float>(uD, uP[256], (int32_t)reps2, 1, 1, 1, 8);
        }
    }
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD, DataCopyExtParams{1, 4, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb17_halving_fold_fp32(GM_ADDR src, GM_ADDR dst, uint32_t L) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> bS, bD;
    pipe.InitBuffer(bS, 65536); pipe.InitBuffer(bD, 256);
    auto uS = bS.Get<float>(); auto uD = bD.Get<float>();
    GlobalTensor<float> gS, gD;
    gS.SetGlobalBuffer((__gm__ float*)src, L);
    gD.SetGlobalBuffer((__gm__ float*)dst, 8);
    DataCopyPad(uS, gS, DataCopyExtParams{1, L * 4, 0, 0, 0}, DataCopyPadExtParams<float>{false,0,0,0});
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    uint32_t cur = L;
    while (cur > 64) {
        uint32_t half_n = cur / 2;
        Add(uS, uS, uS[half_n], half_n);
        PipeBarrier<PIPE_V>();
        cur = half_n;
    }
    WholeReduceSum<float>(uD, uS, (int32_t)cur, 1, 1, 1, 8);
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uD, DataCopyExtParams{1, 4, 0, 0, 0});
}

static float fp16_to_f32(uint16_t h) {
    uint32_t s = (h >> 15) & 1u;
    uint32_t e = (h >> 10) & 0x1Fu;
    uint32_t m = h & 0x3FFu;
    if (e == 0) return ldexpf((float)m, -24) * (s ? -1.0f : 1.0f);
    if (e == 31) return m ? NAN : (s ? -INFINITY : INFINITY);
    return ldexpf((float)(1024 + m), (int)e - 25) * (s ? -1.0f : 1.0f);
}

int main(int argc, char** argv) {
    uint32_t L = (argc > 1) ? (uint32_t)atoi(argv[1]) : 1024;
    aclInit(nullptr); aclrtSetDevice(0); aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS32=nullptr, *dS16=nullptr, *dD32=nullptr, *dD16=nullptr;
    aclrtMalloc((void**)&dS32, 65536, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dS16, 32768, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD32, 256, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD16, 256, ACL_MEM_MALLOC_HUGE_FIRST);

    float h32[16384]; uint16_t h16[16384];
    for (uint32_t i=0;i<L;++i) { h32[i] = 1.0f; h16[i] = 0x3C00; } // exact 1.0 in fp16 & fp32
    aclrtMemcpy(dS32, L * 4, h32, L * 4, ACL_MEMCPY_HOST_TO_DEVICE);
    aclrtMemcpy(dS16, L * 2, h16, L * 2, ACL_MEMCPY_HOST_TO_DEVICE);

    float out_r32 = 0.0f, out_c32 = 0.0f, out_w32 = 0.0f, out_h32 = 0.0f;
    uint16_t out_r16 = 0;

    for (int i=0;i<16;++i) { mb17_reduce_fp32<<<1,nullptr,s>>>(dS32, dD32, L); aclrtSynchronizeStream(s); }
    aclrtMemcpy(&out_r32, 4, dD32, 4, ACL_MEMCPY_DEVICE_TO_HOST);

    for (int i=0;i<16;++i) { mb17_reduce_fp16<<<1,nullptr,s>>>(dS16, dD16, L); aclrtSynchronizeStream(s); }
    aclrtMemcpy(&out_r16, 2, dD16, 2, ACL_MEMCPY_DEVICE_TO_HOST);

    for (int i=0;i<16;++i) { mb17_cast_fp16_fp32_reduce<<<1,nullptr,s>>>(dS16, dD32, L); aclrtSynchronizeStream(s); }
    aclrtMemcpy(&out_c32, 4, dD32, 4, ACL_MEMCPY_DEVICE_TO_HOST);

    for (int i=0;i<16;++i) { mb17_whole_reduce_fp32<<<1,nullptr,s>>>(dS32, dD32, L); aclrtSynchronizeStream(s); }
    aclrtMemcpy(&out_w32, 4, dD32, 4, ACL_MEMCPY_DEVICE_TO_HOST);

    if (L >= 64) {
        for (int i=0;i<16;++i) { mb17_halving_fold_fp32<<<1,nullptr,s>>>(dS32, dD32, L); aclrtSynchronizeStream(s); }
        aclrtMemcpy(&out_h32, 4, dD32, 4, ACL_MEMCPY_DEVICE_TO_HOST);
    }

    printf("MB17 L=%u r32=%.2f r16=%.2f c32=%.2f w32=%.2f h32=%.2f\n",
           L, out_r32, fp16_to_f32(out_r16), out_c32, out_w32, out_h32);

    aclrtFree(dS32); aclrtFree(dS16); aclrtFree(dD32); aclrtFree(dD16);
    aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
