
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cstring>
using namespace AscendC;

extern "C" __global__ __aicore__ void mb15_byte_copy(GM_ADDR src, GM_ADDR dst, uint32_t bytes) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 4096);
    auto ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, bytes);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, bytes);
    DataCopyPad(ub, gS, DataCopyExtParams{1, bytes, 0, 0, 0}, DataCopyPadExtParams<uint8_t>{false,0,0,0});
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    DataCopyPad(gD, ub, DataCopyExtParams{1, bytes, 0, 0, 0});
}
extern "C" __global__ __aicore__ void mb15_unaligned_dc(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 256);
    auto ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, 64);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, 64);
    DataCopy(ub, gS, 64);
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    DataCopy(gD, ub, 64);
}
__aicore__ __attribute__((noinline)) void cold_helper(GM_ADDR dst, uint64_t val) {
    ((__gm__ uint64_t*)dst)[0] = val ^ 0x5A5A5A5AULL;
}
extern "C" __global__ __aicore__ void mb15_noinline_test(GM_ADDR src, GM_ADDR dst, uint32_t flag) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    if (flag == 1) { cold_helper(dst, 0x1122334455667788ULL); return; }
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 4096);
    auto ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, 256); gD.SetGlobalBuffer((__gm__ uint8_t*)dst, 256);
    DataCopy(ub, gS, 256);
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    DataCopy(gD, ub, 256);
}
extern "C" __global__ __aicore__ void mb15_inline_ctrl(GM_ADDR src, GM_ADDR dst, uint32_t flag) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    if (flag == 1) { ((__gm__ uint64_t*)dst)[0] = 0x1122334455667788ULL ^ 0x5A5A5A5AULL; return; }
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 4096);
    auto ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, 256); gD.SetGlobalBuffer((__gm__ uint8_t*)dst, 256);
    DataCopy(ub, gS, 256);
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    DataCopy(gD, ub, 256);
}
int main(int argc, char** argv) {
    int mode = argc > 1 ? atoi(argv[1]) : 0;
    aclInit(nullptr); aclrtSetDevice(0); aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS=nullptr, *dD=nullptr;
    aclrtMalloc((void**)&dS, 4096, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, 4096, ACL_MEM_MALLOC_HUGE_FIRST);
    uint8_t hS[4096], hD[4096];
    for (int i=0;i<4096;++i) hS[i] = (uint8_t)((i*53+7)&0xFF);
    memset(hD, 0xA5, 4096);
    aclrtMemcpy(dS, 4096, hS, 4096, ACL_MEMCPY_HOST_TO_DEVICE);
    aclrtMemcpy(dD, 4096, hD, 4096, ACL_MEMCPY_HOST_TO_DEVICE);
    if (mode == 0) {
        uint32_t widths[] = {17, 18, 64, 128, 256, 512};
        int all_ok = 1;
        for (uint32_t w : widths) {
            memset(hD, 0xA5, 4096);
            aclrtMemcpy(dD, 4096, hD, 4096, ACL_MEMCPY_HOST_TO_DEVICE);
            mb15_byte_copy<<<1,nullptr,s>>>(dS, dD, w); aclrtSynchronizeStream(s);
            aclrtMemcpy(hD, 4096, dD, 4096, ACL_MEMCPY_DEVICE_TO_HOST);
            for (uint32_t i=0;i<w;++i) if (hD[i]!=hS[i]) all_ok=0;
            for (uint32_t i=w;i<w+128;++i) if (hD[i]!=0xA5) all_ok=0;
        }
        printf("BYTE_COPY_6_DTYPES=%s\n", all_ok ? "PASS" : "FAIL");
        mb15_noinline_test<<<1,nullptr,s>>>(dS, dD, 1); aclrtSynchronizeStream(s);
        aclrtMemcpy(hD, 8, dD, 8, ACL_MEMCPY_DEVICE_TO_HOST);
        uint64_t cv = 0; memcpy(&cv, hD, 8);
        printf("NOINLINE_COLD=%s val=0x%llx\n", cv == (0x1122334455667788ULL ^ 0x5A5A5A5AULL) ? "PASS" : "FAIL", (unsigned long long)cv);
        for (int i=0;i<16;++i) { mb15_noinline_test<<<1,nullptr,s>>>(dS, dD, 0); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb15_inline_ctrl<<<1,nullptr,s>>>(dS, dD, 0); aclrtSynchronizeStream(s); }
        aclrtMemcpy(hD, 256, dD, 256, ACL_MEMCPY_DEVICE_TO_HOST);
        printf("NOINLINE_HOT=%s\n", memcmp(hD, hS, 256) == 0 ? "PASS" : "FAIL");
    } else {
        mb15_unaligned_dc<<<1,nullptr,s>>>(dS + 16, dD);
        aclError err = aclrtSynchronizeStream(s);
        aclrtMemcpy(hD, 128, dD, 128, ACL_MEMCPY_DEVICE_TO_HOST);
        int exact_16 = (memcmp(hD, hS + 16, 64) == 0);
        int exact_0  = (memcmp(hD, hS, 64) == 0);
        printf("UNALIGNED_DC_RET=%d exact_offset16=%d silent_align_down_0=%d\n", (int)err, exact_16, exact_0);
    }
    aclrtFree(dS); aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
