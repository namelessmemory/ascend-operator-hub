
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
using namespace AscendC;

constexpr int ITERS = 1000;
#define DEF_PB(NAME, PIPE) \
extern "C" __global__ __aicore__ void mb13_##NAME(GM_ADDR out) { \
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY); \
    for (int i = 0; i < ITERS; ++i) { PipeBarrier<PIPE>(); } \
    if (GetBlockIdx() == 0) ((__gm__ uint64_t*)out)[0] = ITERS; }

#define DEF_EV(NAME, EV) \
extern "C" __global__ __aicore__ void mb13_##NAME(GM_ADDR out) { \
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY); \
    for (int i = 0; i < ITERS; ++i) { SetFlag<EV>(EVENT_ID0); WaitFlag<EV>(EVENT_ID0); } \
    if (GetBlockIdx() == 0) ((__gm__ uint64_t*)out)[0] = ITERS; }

extern "C" __global__ __aicore__ void mb13_noop(GM_ADDR out) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    volatile uint32_t x = 0;
    for (int i = 0; i < ITERS; ++i) { x = x + 1; }
    if (GetBlockIdx() == 0) ((__gm__ uint64_t*)out)[0] = x;
}
DEF_PB(pb_v,    PIPE_V)
DEF_PB(pb_mte2, PIPE_MTE2)
DEF_PB(pb_mte3, PIPE_MTE3)
DEF_PB(pb_all,  PIPE_ALL)
DEF_EV(ev_mte2_v,    HardEvent::MTE2_V)
DEF_EV(ev_v_mte3,    HardEvent::V_MTE3)
DEF_EV(ev_mte2_mte3, HardEvent::MTE2_MTE3)
DEF_EV(ev_mte3_mte2, HardEvent::MTE3_MTE2)
DEF_EV(ev_mte2_s,    HardEvent::MTE2_S)
DEF_EV(ev_s_v,       HardEvent::S_V)
DEF_EV(ev_s_mte3,    HardEvent::S_MTE3)
DEF_EV(ev_v_s,       HardEvent::V_S)

#define RUN16(FN) for (int i=0;i<16;++i) { FN<<<1,nullptr,s>>>(dO); aclrtSynchronizeStream(s); }

int main() {
    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t* dO=nullptr; aclrtMalloc((void**)&dO, 256, ACL_MEM_MALLOC_HUGE_FIRST);
    RUN16(mb13_noop);
    RUN16(mb13_pb_v); RUN16(mb13_pb_mte2); RUN16(mb13_pb_mte3); RUN16(mb13_pb_all);
    RUN16(mb13_ev_mte2_v); RUN16(mb13_ev_v_mte3); RUN16(mb13_ev_mte2_mte3); RUN16(mb13_ev_mte3_mte2);
    RUN16(mb13_ev_mte2_s); RUN16(mb13_ev_s_v); RUN16(mb13_ev_s_mte3); RUN16(mb13_ev_v_s);
    aclrtFree(dO); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
