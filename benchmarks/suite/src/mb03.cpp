
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
#include <cstdlib>
using namespace AscendC;

extern "C" __global__ __aicore__ void mb03_scalar(GM_ADDR tiling, GM_ADDR out, uint32_t tbytes) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    __gm__ uint64_t* t = (__gm__ uint64_t*)tiling;
    uint64_t v = t[0] ^ t[1];
    if (GetBlockIdx() == 0) ((__gm__ uint64_t*)out)[0] = v;
}
extern "C" __global__ __aicore__ void mb03_dcp(GM_ADDR tiling, GM_ADDR out, uint32_t tbytes) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 16384);
    LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gT; gT.SetGlobalBuffer((__gm__ uint8_t*)tiling, tbytes);
    DataCopyExtParams p{1, tbytes, 0, 0, 0};
    DataCopyPadExtParams<uint8_t> pad{false, 0, 0, 0};
    DataCopyPad(ub, gT, p, pad);
    SetFlag<HardEvent::MTE2_S>(EVENT_ID0);
    WaitFlag<HardEvent::MTE2_S>(EVENT_ID0);
    uint64_t v = ub.ReinterpretCast<uint64_t>().GetValue(0);
    if (GetBlockIdx() == 0) ((__gm__ uint64_t*)out)[0] = v;
}
int main() {
    const uint32_t tbs[] = {8, 32, 64, 128, 256, 512, 1024, 2048, 3072, 4096, 8192, 12288};
    const int bds[] = {1, 4, 8, 16, 20, 40};
    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dT=nullptr, *dO=nullptr;
    aclrtMalloc((void**)&dT, 16384, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dO, 256, ACL_MEM_MALLOC_HUGE_FIRST);
    uint64_t h[2048]; for(int i=0;i<2048;++i) h[i]=i*17+5;
    aclrtMemcpy(dT, 16384, h, 16384, ACL_MEMCPY_HOST_TO_DEVICE);
    for (uint32_t tb : tbs) {
        for (int bd : bds) {
            for (int i = 0; i < 16; ++i) { mb03_scalar<<<bd, nullptr, s>>>(dT, dO, tb); aclrtSynchronizeStream(s); }
            for (int i = 0; i < 16; ++i) { mb03_dcp<<<bd, nullptr, s>>>(dT, dO, tb); aclrtSynchronizeStream(s); }
        }
    }
    aclrtFree(dT); aclrtFree(dO); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
