
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cstring>

using namespace AscendC;

extern "C" __global__ __aicore__ void mb01_empty_aiv(GM_ADDR tiling) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    __gm__ uint64_t* t = (__gm__ uint64_t*)tiling;
    volatile uint64_t v = t[0];
    (void)v;
}
extern "C" __global__ __aicore__ void mb01_empty_mix_aiv(GM_ADDR tiling) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_MIX_AIV_1_0);
    __gm__ uint64_t* t = (__gm__ uint64_t*)tiling;
    volatile uint64_t v = t[0];
    (void)v;
}
extern "C" __global__ __aicore__ void mb01_empty_aic(GM_ADDR tiling) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIC_ONLY);
    __gm__ uint64_t* t = (__gm__ uint64_t*)tiling;
    volatile uint64_t v = t[0];
    (void)v;
}
extern "C" __global__ __aicore__ void mb01_empty_mix_aic(GM_ADDR tiling) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_MIX_AIC_1_2);
    __gm__ uint64_t* t = (__gm__ uint64_t*)tiling;
    volatile uint64_t v = t[0];
    (void)v;
}

__aicore__ inline void copy32b_pad(GM_ADDR src, GM_ADDR dst) {
    if ASCEND_IS_AIV {
        if (GetBlockIdx() == 0) {
            TPipe pipe;
            TBuf<TPosition::VECCALC> buf;
            pipe.InitBuffer(buf, 256);
            LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
            GlobalTensor<uint8_t> gSrc, gDst;
            gSrc.SetGlobalBuffer((__gm__ uint8_t*)src, 64);
            gDst.SetGlobalBuffer((__gm__ uint8_t*)dst, 64);
            DataCopyExtParams p{1, 32, 0, 0, 0};
            DataCopyPadExtParams<uint8_t> pad{false, 0, 0, 0};
            DataCopyPad(ub, gSrc, p, pad);
            SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
            WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
            DataCopyPad(gDst, ub, p);
        }
    }
}

extern "C" __global__ __aicore__ void mb01_copy32_aiv(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    copy32b_pad(src, dst);
}
extern "C" __global__ __aicore__ void mb01_copy32_mix_aiv(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_MIX_AIV_1_0);
    copy32b_pad(src, dst);
}
extern "C" __global__ __aicore__ void mb01_copy32_mix_aic(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_MIX_AIC_1_2);
    copy32b_pad(src, dst);
}

int main(int argc, char** argv) {
    const char* mode = argc > 1 ? argv[1] : "empty_aiv";
    int bdim = argc > 2 ? atoi(argv[2]) : 1;
    int rep = argc > 3 ? atoi(argv[3]) : 16;
    aclInit(nullptr);
    aclrtSetDevice(0);
    aclrtStream s = nullptr;
    aclrtCreateStream(&s);
    uint8_t *dSrc = nullptr, *dDst = nullptr, *dTil = nullptr;
    aclrtMalloc((void**)&dTil, 64, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dSrc, 512, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dDst, 512, ACL_MEM_MALLOC_HUGE_FIRST);
    uint8_t hSrc[512], hDst[512];
    for (int i = 0; i < 512; ++i) hSrc[i] = (uint8_t)((i * 37 + 13) & 0xFF);
    memset(hDst, 0xA5, 512);
    aclrtMemcpy(dSrc, 512, hSrc, 512, ACL_MEMCPY_HOST_TO_DEVICE);
    aclrtMemcpy(dDst, 512, hDst, 512, ACL_MEMCPY_HOST_TO_DEVICE);
    uint64_t ht[8] = {42};
    aclrtMemcpy(dTil, 64, ht, 64, ACL_MEMCPY_HOST_TO_DEVICE);

    bool check_copy = false;
    for (int i = 0; i < rep; ++i) {
        if (!strcmp(mode, "empty_aiv")) mb01_empty_aiv<<<bdim, nullptr, s>>>(dTil);
        else if (!strcmp(mode, "empty_mix_aiv")) mb01_empty_mix_aiv<<<bdim, nullptr, s>>>(dTil);
        else if (!strcmp(mode, "empty_aic")) mb01_empty_aic<<<bdim, nullptr, s>>>(dTil);
        else if (!strcmp(mode, "empty_mix_aic")) mb01_empty_mix_aic<<<bdim, nullptr, s>>>(dTil);
        else if (!strcmp(mode, "copy32_aiv")) { mb01_copy32_aiv<<<bdim, nullptr, s>>>(dSrc, dDst); check_copy = true; }
        else if (!strcmp(mode, "copy32_mix_aiv")) { mb01_copy32_mix_aiv<<<bdim, nullptr, s>>>(dSrc, dDst); check_copy = true; }
        else if (!strcmp(mode, "copy32_mix_aic")) { mb01_copy32_mix_aic<<<bdim, nullptr, s>>>(dSrc, dDst); check_copy = true; }
        aclrtSynchronizeStream(s);
    }
    int pass = 1;
    if (check_copy) {
        aclrtMemcpy(hDst, 512, dDst, 512, ACL_MEMCPY_DEVICE_TO_HOST);
        for (int i = 0; i < 32; ++i) if (hDst[i] != hSrc[i]) pass = 0;
        for (int i = 32; i < 512; ++i) if (hDst[i] != 0xA5) pass = 0;
    }
    printf("VERIFY=%s mode=%s bdim=%d\n", pass ? "PASS" : "FAIL", mode, bdim);
    aclrtFree(dTil); aclrtFree(dSrc); aclrtFree(dDst);
    aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return pass ? 0 : 2;
}
