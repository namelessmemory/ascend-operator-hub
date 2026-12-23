
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
using namespace AscendC;

extern "C" __global__ __aicore__ void mb11_direct(GM_ADDR ptrs, GM_ADDR out, uint32_t n, uint32_t loops) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    __gm__ uint64_t* p = (__gm__ uint64_t*)ptrs;
    uint64_t acc = 0;
    for (uint32_t l = 0; l < loops; ++l) {
        for (uint32_t i = 0; i < n; ++i) {
            acc ^= *(__gm__ uint64_t*)(p[i]);
        }
    }
    if (GetBlockIdx() == 0) ((__gm__ uint64_t*)out)[0] = acc;
}

extern "C" __global__ __aicore__ void mb11_hoist(GM_ADDR ptrs, GM_ADDR out, uint32_t n, uint32_t loops) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    __gm__ uint64_t* p = (__gm__ uint64_t*)ptrs;
    uint64_t local[128];
    for (uint32_t i = 0; i < n; ++i) local[i] = p[i];
    uint64_t acc = 0;
    for (uint32_t l = 0; l < loops; ++l) {
        for (uint32_t i = 0; i < n; ++i) {
            acc ^= *(__gm__ uint64_t*)(local[i]);
        }
    }
    if (GetBlockIdx() == 0) ((__gm__ uint64_t*)out)[0] = acc;
}

extern "C" __global__ __aicore__ void mb11_ub_prefetch(GM_ADDR ptrs, GM_ADDR out, uint32_t n, uint32_t loops) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 2048);
    auto ub = buf.Get<uint64_t>();
    GlobalTensor<uint8_t> gP; gP.SetGlobalBuffer((__gm__ uint8_t*)ptrs, n * 8);
    DataCopyPad(ub.ReinterpretCast<uint8_t>(), gP, DataCopyExtParams{1, n * 8, 0, 0, 0}, DataCopyPadExtParams<uint8_t>{false,0,0,0});
    SetFlag<HardEvent::MTE2_S>(EVENT_ID0); WaitFlag<HardEvent::MTE2_S>(EVENT_ID0);
    uint64_t acc = 0;
    for (uint32_t l = 0; l < loops; ++l) {
        for (uint32_t i = 0; i < n; ++i) {
            acc ^= *(__gm__ uint64_t*)(ub.GetValue(i));
        }
    }
    if (GetBlockIdx() == 0) ((__gm__ uint64_t*)out)[0] = acc;
}

int main() {
    const uint32_t ns[] = {2, 4, 8, 16, 32, 64, 128};
    const uint32_t ls[] = {1, 4, 16};
    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dPtrs=nullptr, *dData=nullptr, *dOut=nullptr;
    aclrtMalloc((void**)&dPtrs, 1024, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dData, 128 * 256, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dOut, 256, ACL_MEM_MALLOC_HUGE_FIRST);
    uint64_t hP[128];
    for (int i=0;i<128;++i) hP[i] = (uint64_t)(dData + i * 256);
    aclrtMemcpy(dPtrs, 1024, hP, 1024, ACL_MEMCPY_HOST_TO_DEVICE);
    for (uint32_t n : ns) {
        for (uint32_t l : ls) {
            for (int i=0;i<16;++i) { mb11_direct<<<1,nullptr,s>>>(dPtrs, dOut, n, l); aclrtSynchronizeStream(s); }
            for (int i=0;i<16;++i) { mb11_hoist<<<1,nullptr,s>>>(dPtrs, dOut, n, l); aclrtSynchronizeStream(s); }
            for (int i=0;i<16;++i) { mb11_ub_prefetch<<<1,nullptr,s>>>(dPtrs, dOut, n, l); aclrtSynchronizeStream(s); }
        }
    }
    aclrtFree(dPtrs); aclrtFree(dData); aclrtFree(dOut); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
