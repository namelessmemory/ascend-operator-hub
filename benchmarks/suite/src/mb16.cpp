
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cmath>
using namespace AscendC;

constexpr uint32_t ELEMS32 = 1024; // 4KB FP32
constexpr uint32_t ELEMS16 = 2048; // 4KB FP16

extern "C" __global__ __aicore__ void mb16_atomic_all_fp32(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 8192);
    auto ub = buf.Get<float>();
    GlobalTensor<float> gS, gD;
    gS.SetGlobalBuffer((__gm__ float*)src, ELEMS32);
    gD.SetGlobalBuffer((__gm__ float*)dst, ELEMS32);
    DataCopy(ub, gS, ELEMS32);
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    SetAtomicAdd<float>();
    DataCopy(gD, ub, ELEMS32);
    SetAtomicNone();
}

extern "C" __global__ __aicore__ void mb16_atomic_bnd_fp32(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t bid = GetBlockIdx();
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 8192);
    auto ub = buf.Get<float>();
    GlobalTensor<float> gS, gD;
    gS.SetGlobalBuffer((__gm__ float*)src, ELEMS32);
    gD.SetGlobalBuffer((__gm__ float*)dst + (bid % 2) * 512, ELEMS32);
    DataCopy(ub, gS, ELEMS32);
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    SetAtomicAdd<float>();
    DataCopy(gD, ub, ELEMS32);
    SetAtomicNone();
}

extern "C" __global__ __aicore__ void mb16_atomic_no_fp32(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t bid = GetBlockIdx();
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 8192);
    auto ub = buf.Get<float>();
    GlobalTensor<float> gS, gD;
    gS.SetGlobalBuffer((__gm__ float*)src, ELEMS32);
    gD.SetGlobalBuffer((__gm__ float*)dst + bid * ELEMS32, ELEMS32);
    DataCopy(ub, gS, ELEMS32);
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    SetAtomicAdd<float>();
    DataCopy(gD, ub, ELEMS32);
    SetAtomicNone();
}

extern "C" __global__ __aicore__ void mb16_atomic_all_fp16(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 8192);
    auto ub = buf.Get<half>();
    GlobalTensor<half> gS, gD;
    gS.SetGlobalBuffer((__gm__ half*)src, ELEMS16);
    gD.SetGlobalBuffer((__gm__ half*)dst, ELEMS16);
    DataCopy(ub, gS, ELEMS16);
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    SetAtomicAdd<half>();
    DataCopy(gD, ub, ELEMS16);
    SetAtomicNone();
}

extern "C" __global__ __aicore__ void mb16_ws_write_fp32(GM_ADDR src, GM_ADDR ws) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t bid = GetBlockIdx();
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 8192);
    auto ub = buf.Get<float>();
    GlobalTensor<float> gS, gW;
    gS.SetGlobalBuffer((__gm__ float*)src, ELEMS32);
    gW.SetGlobalBuffer((__gm__ float*)ws + bid * ELEMS32, ELEMS32);
    DataCopy(ub, gS, ELEMS32);
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    DataCopy(gW, ub, ELEMS32);
}

extern "C" __global__ __aicore__ void mb16_ws_reduce_fp32(GM_ADDR ws, GM_ADDR dst, uint32_t k) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> bAcc, bTmp;
    pipe.InitBuffer(bAcc, 8192); pipe.InitBuffer(bTmp, 8192);
    auto acc = bAcc.Get<float>(); auto tmp = bTmp.Get<float>();
    Duplicate(acc, 0.0f, ELEMS32);
    PipeBarrier<PIPE_V>();
    GlobalTensor<float> gW, gD;
    gD.SetGlobalBuffer((__gm__ float*)dst, ELEMS32);
    for (uint32_t i = 0; i < k; ++i) {
        gW.SetGlobalBuffer((__gm__ float*)ws + i * ELEMS32, ELEMS32);
        DataCopy(tmp, gW, ELEMS32);
        SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
        Add(acc, acc, tmp, ELEMS32);
        PipeBarrier<PIPE_V>();
    }
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopy(gD, acc, ELEMS32);
}

int main(int argc, char** argv) {
    int k = (argc > 1) ? atoi(argv[1]) : 40;
    aclInit(nullptr); aclrtSetDevice(0); aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS=nullptr, *dD=nullptr, *dW=nullptr, *dS16=nullptr, *dD16=nullptr;
    aclrtMalloc((void**)&dS, 4096, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, 40 * 4096 + 4096, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dW, 40 * 4096, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dS16, 4096, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD16, 4096, ACL_MEM_MALLOC_HUGE_FIRST);

    float hOnes[ELEMS32], hOut[ELEMS32];
    uint16_t hOnes16[ELEMS16];
    for (uint32_t i=0;i<ELEMS32;++i) hOnes[i] = 1.0f;
    for (uint32_t i=0;i<ELEMS16;++i) hOnes16[i] = 0x3C00;
    aclrtMemcpy(dS, 4096, hOnes, 4096, ACL_MEMCPY_HOST_TO_DEVICE);
    aclrtMemcpy(dS16, 4096, hOnes16, 4096, ACL_MEMCPY_HOST_TO_DEVICE);
    aclrtMemset(dD, 4096, 0, 4096);
    aclrtMemset(dD16, 4096, 0, 4096);

    // Separated loops! Every kernel runs 16 consecutive times cleanly
    for (int i=0;i<16;++i) { mb16_atomic_all_fp32<<<k,nullptr,s>>>(dS, dD); aclrtSynchronizeStream(s); }
    aclrtMemcpy(hOut, 4096, dD, 4096, ACL_MEMCPY_DEVICE_TO_HOST);
    bool atom_ok = (fabsf(hOut[0] - 16.0f * k) < 1e-3f) && (fabsf(hOut[1023] - 16.0f * k) < 1e-3f);
    float atom_val = hOut[0];

    for (int i=0;i<16;++i) { mb16_atomic_bnd_fp32<<<k,nullptr,s>>>(dS, dD); aclrtSynchronizeStream(s); }
    for (int i=0;i<16;++i) { mb16_atomic_no_fp32<<<k,nullptr,s>>>(dS, dD); aclrtSynchronizeStream(s); }
    for (int i=0;i<16;++i) { mb16_atomic_all_fp16<<<k,nullptr,s>>>(dS16, dD16); aclrtSynchronizeStream(s); }
    for (int i=0;i<16;++i) { mb16_ws_write_fp32<<<k,nullptr,s>>>(dS, dW); aclrtSynchronizeStream(s); }
    for (int i=0;i<16;++i) { mb16_ws_reduce_fp32<<<1,nullptr,s>>>(dW, dD, k); aclrtSynchronizeStream(s); }
    aclrtMemcpy(hOut, 4096, dD, 4096, ACL_MEMCPY_DEVICE_TO_HOST);
    bool ws_ok = (fabsf(hOut[0] - (float)k) < 1e-3f) && (fabsf(hOut[1023] - (float)k) < 1e-3f);
    printf("MB16 k=%d atom_val=%.1f atom_ok=%d ws_val=%.1f ws_ok=%d\n", k, atom_val, atom_ok?1:0, hOut[0], ws_ok?1:0);

    aclrtFree(dS); aclrtFree(dD); aclrtFree(dW); aclrtFree(dS16); aclrtFree(dD16);
    aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
