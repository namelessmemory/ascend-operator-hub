
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdint>
using namespace AscendC;
extern "C" __global__ __aicore__ void mb14_k(GM_ADDR s, GM_ADDR d, uint32_t total) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 32768);
    auto ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD; gS.SetGlobalBuffer((__gm__ uint8_t*)s, total); gD.SetGlobalBuffer((__gm__ uint8_t*)d, total);
    uint64_t acc = 0;
    for (uint32_t pos = 0; pos < total; pos += 32768) {
        volatile uint64_t arr[32]; for(int j=0;j<32;++j) arr[j]=(uint64_t)j+pos;
        DataCopy(ub, gS[pos], 32768);
        SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
        DataCopy(gD[pos], ub, 32768);
        SetFlag<HardEvent::MTE3_MTE2>(EVENT_ID0); WaitFlag<HardEvent::MTE3_MTE2>(EVENT_ID0);
        for(int j=0;j<32;++j) acc ^= arr[j];
    }
    if (acc == 0xDEADBEEF12345678ULL) ((__gm__ uint64_t*)d)[0] = acc;
}
int main() {
    aclInit(nullptr); aclrtSetDevice(0); aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS=nullptr, *dD=nullptr;
    aclrtMalloc((void**)&dS, 1048576, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, 1048576, ACL_MEM_MALLOC_HUGE_FIRST);
    for (int i=0;i<16;++i) { mb14_k<<<1,nullptr,s>>>(dS, dD, 1048576); aclrtSynchronizeStream(s); }
    aclrtFree(dS); aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
