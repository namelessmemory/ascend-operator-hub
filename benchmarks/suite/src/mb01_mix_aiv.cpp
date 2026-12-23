
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cstring>
using namespace AscendC;

extern "C" __global__ __aicore__ void mb01_empty_mix_aiv(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_MIX_AIV_1_0);
    volatile uint64_t x = *((__gm__ uint64_t*)src);
    (void)x;
}

extern "C" __global__ __aicore__ void mb01_empty_aiv_only(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    volatile uint64_t x = *((__gm__ uint64_t*)src);
    (void)x;
}

extern "C" __global__ __aicore__ void mb01_copy32_mix_aiv(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_MIX_AIV_1_0);
    if (GetBlockIdx() != 0) return;
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 256);
    auto ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, 32);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, 32);
    DataCopyPad(ub, gS, DataCopyExtParams{1, 32, 0, 0, 0}, DataCopyPadExtParams<uint8_t>{false,0,0,0});
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    DataCopyPad(gD, ub, DataCopyExtParams{1, 32, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb01_copy32_aiv_only(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    if (GetBlockIdx() != 0) return;
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 256);
    auto ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, 32);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, 32);
    DataCopyPad(ub, gS, DataCopyExtParams{1, 32, 0, 0, 0}, DataCopyPadExtParams<uint8_t>{false,0,0,0});
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    DataCopyPad(gD, ub, DataCopyExtParams{1, 32, 0, 0, 0});
}

int main(int argc, char** argv) {
    int mode = (argc > 1) ? atoi(argv[1]) : 0; // 0=empty_mix_aiv,1=empty_aiv,2=copy32_mix_aiv,3=copy32_aiv
    uint32_t bd = (argc > 2) ? (uint32_t)atoi(argv[2]) : 1;
    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS=nullptr, *dD=nullptr;
    aclrtMalloc((void**)&dS, 256, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, 256, ACL_MEM_MALLOC_HUGE_FIRST);
    uint8_t hS[32], hD[32];
    for (int i=0;i<32;++i) { hS[i] = (uint8_t)(0x30 + i); hD[i] = 0xAA; }
    aclrtMemcpy(dS, 32, hS, 32, ACL_MEMCPY_HOST_TO_DEVICE);
    aclrtMemcpy(dD, 32, hD, 32, ACL_MEMCPY_HOST_TO_DEVICE);
    aclrtEvent e0[16], e1[16];
    for (int i=0;i<16;++i) { aclrtCreateEvent(&e0[i]); aclrtCreateEvent(&e1[i]); }
    aclError err = ACL_SUCCESS;
    for (int i=0;i<16;++i) {
        aclrtRecordEvent(e0[i], s);
        if (mode == 0) mb01_empty_mix_aiv<<<bd, nullptr, s>>>(dS, dD);
        else if (mode == 1) mb01_empty_aiv_only<<<bd, nullptr, s>>>(dS, dD);
        else if (mode == 2) mb01_copy32_mix_aiv<<<bd, nullptr, s>>>(dS, dD);
        else mb01_copy32_aiv_only<<<bd, nullptr, s>>>(dS, dD);
        aclrtRecordEvent(e1[i], s);
        err = aclrtSynchronizeStream(s);
        if (err != ACL_SUCCESS) break;
    }
    if (err != ACL_SUCCESS) {
        printf("ERROR=%d\n", (int)err);
        return 3;
    }
    int vpass = 1;
    if (mode >= 2) {
        aclrtMemcpy(hD, 32, dD, 32, ACL_MEMCPY_DEVICE_TO_HOST);
        vpass = (memcmp(hS, hD, 32) == 0) ? 1 : 0;
    }
    printf("VERIFY=%s CALLS_US", vpass ? "PASS" : "FAIL");
    for (int i=0;i<16;++i) {
        float ms = 0.0f;
        aclrtEventElapsedTime(&ms, e0[i], e1[i]);
        printf(" %.3f", ms * 1000.0f);
        aclrtDestroyEvent(e0[i]); aclrtDestroyEvent(e1[i]);
    }
    printf("\n");
    aclrtFree(dS); aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return vpass ? 0 : 2;
}
