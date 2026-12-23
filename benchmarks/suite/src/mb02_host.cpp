
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>

extern "C" __global__ __aicore__ void mb02_small_fn(GM_ADDR src, GM_ADDR dst);
extern "C" __global__ __aicore__ void mb02_big_switch_4k(GM_ADDR src, GM_ADDR dst, uint32_t sel);
extern "C" __global__ __aicore__ void mb02_tu_k0(GM_ADDR src, GM_ADDR dst);
extern "C" __global__ __aicore__ void mb02_tu_k1(GM_ADDR src, GM_ADDR dst);
extern "C" __global__ __aicore__ void mb02_tu_k2(GM_ADDR src, GM_ADDR dst);
extern "C" __global__ __aicore__ void mb02_tu_k3(GM_ADDR src, GM_ADDR dst);
extern "C" __global__ __aicore__ void mb02_tu_k4(GM_ADDR src, GM_ADDR dst);

int main() {
    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS=nullptr, *dD=nullptr;
    aclrtMalloc((void**)&dS, 4096, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, 4096, ACL_MEM_MALLOC_HUGE_FIRST);

    // ABBA: small_fn (A1) vs big_switch_4k sel=99 early-return (B1/B2) vs small_fn (A2)
    for (int i=0;i<16;++i) { mb02_small_fn<<<1,nullptr,s>>>(dS, dD); aclrtSynchronizeStream(s); }
    for (int i=0;i<16;++i) { mb02_big_switch_4k<<<1,nullptr,s>>>(dS, dD, 99u); aclrtSynchronizeStream(s); }
    for (int i=0;i<16;++i) { mb02_big_switch_4k<<<1,nullptr,s>>>(dS, dD, 99u); aclrtSynchronizeStream(s); }
    for (int i=0;i<16;++i) { mb02_small_fn<<<1,nullptr,s>>>(dS, dD); aclrtSynchronizeStream(s); }

    // big_switch_4k active case (sel=0..15 rotating across branches)
    for (int i=0;i<16;++i) { mb02_big_switch_4k<<<1,nullptr,s>>>(dS, dD, (uint32_t)(i & 15)); aclrtSynchronizeStream(s); }

    // Single TU baseline vs 5 separate .o TUs rotation
    for (int i=0;i<16;++i) { mb02_tu_k0<<<1,nullptr,s>>>(dS, dD); aclrtSynchronizeStream(s); }
    for (int i=0;i<16;++i) {
        int m = i % 5;
        if (m == 0) mb02_tu_k0<<<1,nullptr,s>>>(dS, dD);
        else if (m == 1) mb02_tu_k1<<<1,nullptr,s>>>(dS, dD);
        else if (m == 2) mb02_tu_k2<<<1,nullptr,s>>>(dS, dD);
        else if (m == 3) mb02_tu_k3<<<1,nullptr,s>>>(dS, dD);
        else mb02_tu_k4<<<1,nullptr,s>>>(dS, dD);
        aclrtSynchronizeStream(s);
    }

    aclrtFree(dS); aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
