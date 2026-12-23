
#include "kernel_operator.h"
using namespace AscendC;

extern "C" __global__ __aicore__ void mb02_tu_k0(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> b; pipe.InitBuffer(b, 2048);
    auto u = b.Get<float>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, 32);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, 32);
    DataCopyPad(u.ReinterpretCast<uint8_t>(), gS, DataCopyExtParams{1, 32, 0, 0, 0}, DataCopyPadExtParams<uint8_t>{false,0,0,0});
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    Adds(u, u, (float)(0.0f), 64);
    PipeBarrier<PIPE_V>();
    Muls(u, u, 1.0f, 64);
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, u.ReinterpretCast<uint8_t>(), DataCopyExtParams{1, 32, 0, 0, 0});
}
