
#include "kernel_operator.h"
using namespace AscendC;

extern "C" __global__ __aicore__ void mb02_small_fn(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> b; pipe.InitBuffer(b, 1024);
    auto u = b.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, 32);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, 32);
    DataCopyPad(u, gS, DataCopyExtParams{1, 32, 0, 0, 0}, DataCopyPadExtParams<uint8_t>{false,0,0,0});
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    DataCopyPad(gD, u, DataCopyExtParams{1, 32, 0, 0, 0});
}

extern "C" __global__ __aicore__ void mb02_big_switch_4k(GM_ADDR src, GM_ADDR dst, uint32_t sel) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    TPipe pipe; TBuf<TPosition::VECCALC> bA, bB, bT;
    pipe.InitBuffer(bA, 2048); pipe.InitBuffer(bB, 2048); pipe.InitBuffer(bT, 2048);
    auto uA = bA.Get<float>(); auto uB = bB.Get<float>(); auto uT = bT.Get<float>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, 32);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, 32);
    if (sel == 99u) {
        DataCopyPad(uA.ReinterpretCast<uint8_t>(), gS, DataCopyExtParams{1, 32, 0, 0, 0}, DataCopyPadExtParams<uint8_t>{false,0,0,0});
        SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
        DataCopyPad(gD, uA.ReinterpretCast<uint8_t>(), DataCopyExtParams{1, 32, 0, 0, 0});
        return;
    }
    DataCopyPad(uA.ReinterpretCast<uint8_t>(), gS, DataCopyExtParams{1, 32, 0, 0, 0}, DataCopyPadExtParams<uint8_t>{false,0,0,0});
    SetFlag<HardEvent::MTE2_V>(EVENT_ID0); WaitFlag<HardEvent::MTE2_V>(EVENT_ID0);
    switch (sel & 15u) {

        case 0: {
            Adds(uT, uA, (float)(1.25f), 256);
            PipeBarrier<PIPE_V>();
            Muls(uB, uT, (float)(1.5f), 256);
            PipeBarrier<PIPE_V>();
            Maxs(uT, uB, (float)(-1.0f), 256);
            PipeBarrier<PIPE_V>();
            Mins(uB, uT, (float)(10.0f), 256);
            PipeBarrier<PIPE_V>();
            Add(uT, uB, uA, 256);
            PipeBarrier<PIPE_V>();
            Mul(uA, uT, uB, 256);
            PipeBarrier<PIPE_V>();
            Sub(uB, uA, uT, 256);
            PipeBarrier<PIPE_V>();
            Adds(uA, uB, (float)(1.75f), 256);
            break;
        }

        case 1: {
            Adds(uT, uA, (float)(2.25f), 256);
            PipeBarrier<PIPE_V>();
            Muls(uB, uT, (float)(2.5f), 256);
            PipeBarrier<PIPE_V>();
            Maxs(uT, uB, (float)(-2.0f), 256);
            PipeBarrier<PIPE_V>();
            Mins(uB, uT, (float)(11.0f), 256);
            PipeBarrier<PIPE_V>();
            Add(uT, uB, uA, 256);
            PipeBarrier<PIPE_V>();
            Mul(uA, uT, uB, 256);
            PipeBarrier<PIPE_V>();
            Sub(uB, uA, uT, 256);
            PipeBarrier<PIPE_V>();
            Adds(uA, uB, (float)(4.75f), 256);
            break;
        }

        case 2: {
            Adds(uT, uA, (float)(3.25f), 256);
            PipeBarrier<PIPE_V>();
            Muls(uB, uT, (float)(3.5f), 256);
            PipeBarrier<PIPE_V>();
            Maxs(uT, uB, (float)(-3.0f), 256);
            PipeBarrier<PIPE_V>();
            Mins(uB, uT, (float)(12.0f), 256);
            PipeBarrier<PIPE_V>();
            Add(uT, uB, uA, 256);
            PipeBarrier<PIPE_V>();
            Mul(uA, uT, uB, 256);
            PipeBarrier<PIPE_V>();
            Sub(uB, uA, uT, 256);
            PipeBarrier<PIPE_V>();
            Adds(uA, uB, (float)(7.75f), 256);
            break;
        }

        case 3: {
            Adds(uT, uA, (float)(4.25f), 256);
            PipeBarrier<PIPE_V>();
            Muls(uB, uT, (float)(4.5f), 256);
            PipeBarrier<PIPE_V>();
            Maxs(uT, uB, (float)(-4.0f), 256);
            PipeBarrier<PIPE_V>();
            Mins(uB, uT, (float)(13.0f), 256);
            PipeBarrier<PIPE_V>();
            Add(uT, uB, uA, 256);
            PipeBarrier<PIPE_V>();
            Mul(uA, uT, uB, 256);
            PipeBarrier<PIPE_V>();
            Sub(uB, uA, uT, 256);
            PipeBarrier<PIPE_V>();
            Adds(uA, uB, (float)(10.75f), 256);
            break;
        }

        case 4: {
            Adds(uT, uA, (float)(5.25f), 256);
            PipeBarrier<PIPE_V>();
            Muls(uB, uT, (float)(5.5f), 256);
            PipeBarrier<PIPE_V>();
            Maxs(uT, uB, (float)(-5.0f), 256);
            PipeBarrier<PIPE_V>();
            Mins(uB, uT, (float)(14.0f), 256);
            PipeBarrier<PIPE_V>();
            Add(uT, uB, uA, 256);
            PipeBarrier<PIPE_V>();
            Mul(uA, uT, uB, 256);
            PipeBarrier<PIPE_V>();
            Sub(uB, uA, uT, 256);
            PipeBarrier<PIPE_V>();
            Adds(uA, uB, (float)(13.75f), 256);
            break;
        }

        case 5: {
            Adds(uT, uA, (float)(6.25f), 256);
            PipeBarrier<PIPE_V>();
            Muls(uB, uT, (float)(6.5f), 256);
            PipeBarrier<PIPE_V>();
            Maxs(uT, uB, (float)(-6.0f), 256);
            PipeBarrier<PIPE_V>();
            Mins(uB, uT, (float)(15.0f), 256);
            PipeBarrier<PIPE_V>();
            Add(uT, uB, uA, 256);
            PipeBarrier<PIPE_V>();
            Mul(uA, uT, uB, 256);
            PipeBarrier<PIPE_V>();
            Sub(uB, uA, uT, 256);
            PipeBarrier<PIPE_V>();
            Adds(uA, uB, (float)(16.75f), 256);
            break;
        }

        case 6: {
            Adds(uT, uA, (float)(7.25f), 256);
            PipeBarrier<PIPE_V>();
            Muls(uB, uT, (float)(7.5f), 256);
            PipeBarrier<PIPE_V>();
            Maxs(uT, uB, (float)(-7.0f), 256);
            PipeBarrier<PIPE_V>();
            Mins(uB, uT, (float)(16.0f), 256);
            PipeBarrier<PIPE_V>();
            Add(uT, uB, uA, 256);
            PipeBarrier<PIPE_V>();
            Mul(uA, uT, uB, 256);
            PipeBarrier<PIPE_V>();
            Sub(uB, uA, uT, 256);
            PipeBarrier<PIPE_V>();
            Adds(uA, uB, (float)(19.75f), 256);
            break;
        }

        case 7: {
            Adds(uT, uA, (float)(8.25f), 256);
            PipeBarrier<PIPE_V>();
            Muls(uB, uT, (float)(1.5f), 256);
            PipeBarrier<PIPE_V>();
            Maxs(uT, uB, (float)(-8.0f), 256);
            PipeBarrier<PIPE_V>();
            Mins(uB, uT, (float)(17.0f), 256);
            PipeBarrier<PIPE_V>();
            Add(uT, uB, uA, 256);
            PipeBarrier<PIPE_V>();
            Mul(uA, uT, uB, 256);
            PipeBarrier<PIPE_V>();
            Sub(uB, uA, uT, 256);
            PipeBarrier<PIPE_V>();
            Adds(uA, uB, (float)(22.75f), 256);
            break;
        }

        case 8: {
            Adds(uT, uA, (float)(9.25f), 256);
            PipeBarrier<PIPE_V>();
            Muls(uB, uT, (float)(2.5f), 256);
            PipeBarrier<PIPE_V>();
            Maxs(uT, uB, (float)(-9.0f), 256);
            PipeBarrier<PIPE_V>();
            Mins(uB, uT, (float)(18.0f), 256);
            PipeBarrier<PIPE_V>();
            Add(uT, uB, uA, 256);
            PipeBarrier<PIPE_V>();
            Mul(uA, uT, uB, 256);
            PipeBarrier<PIPE_V>();
            Sub(uB, uA, uT, 256);
            PipeBarrier<PIPE_V>();
            Adds(uA, uB, (float)(25.75f), 256);
            break;
        }

        case 9: {
            Adds(uT, uA, (float)(10.25f), 256);
            PipeBarrier<PIPE_V>();
            Muls(uB, uT, (float)(3.5f), 256);
            PipeBarrier<PIPE_V>();
            Maxs(uT, uB, (float)(-10.0f), 256);
            PipeBarrier<PIPE_V>();
            Mins(uB, uT, (float)(19.0f), 256);
            PipeBarrier<PIPE_V>();
            Add(uT, uB, uA, 256);
            PipeBarrier<PIPE_V>();
            Mul(uA, uT, uB, 256);
            PipeBarrier<PIPE_V>();
            Sub(uB, uA, uT, 256);
            PipeBarrier<PIPE_V>();
            Adds(uA, uB, (float)(28.75f), 256);
            break;
        }

        case 10: {
            Adds(uT, uA, (float)(11.25f), 256);
            PipeBarrier<PIPE_V>();
            Muls(uB, uT, (float)(4.5f), 256);
            PipeBarrier<PIPE_V>();
            Maxs(uT, uB, (float)(-11.0f), 256);
            PipeBarrier<PIPE_V>();
            Mins(uB, uT, (float)(20.0f), 256);
            PipeBarrier<PIPE_V>();
            Add(uT, uB, uA, 256);
            PipeBarrier<PIPE_V>();
            Mul(uA, uT, uB, 256);
            PipeBarrier<PIPE_V>();
            Sub(uB, uA, uT, 256);
            PipeBarrier<PIPE_V>();
            Adds(uA, uB, (float)(31.75f), 256);
            break;
        }

        case 11: {
            Adds(uT, uA, (float)(12.25f), 256);
            PipeBarrier<PIPE_V>();
            Muls(uB, uT, (float)(5.5f), 256);
            PipeBarrier<PIPE_V>();
            Maxs(uT, uB, (float)(-12.0f), 256);
            PipeBarrier<PIPE_V>();
            Mins(uB, uT, (float)(21.0f), 256);
            PipeBarrier<PIPE_V>();
            Add(uT, uB, uA, 256);
            PipeBarrier<PIPE_V>();
            Mul(uA, uT, uB, 256);
            PipeBarrier<PIPE_V>();
            Sub(uB, uA, uT, 256);
            PipeBarrier<PIPE_V>();
            Adds(uA, uB, (float)(34.75f), 256);
            break;
        }

        case 12: {
            Adds(uT, uA, (float)(13.25f), 256);
            PipeBarrier<PIPE_V>();
            Muls(uB, uT, (float)(6.5f), 256);
            PipeBarrier<PIPE_V>();
            Maxs(uT, uB, (float)(-13.0f), 256);
            PipeBarrier<PIPE_V>();
            Mins(uB, uT, (float)(22.0f), 256);
            PipeBarrier<PIPE_V>();
            Add(uT, uB, uA, 256);
            PipeBarrier<PIPE_V>();
            Mul(uA, uT, uB, 256);
            PipeBarrier<PIPE_V>();
            Sub(uB, uA, uT, 256);
            PipeBarrier<PIPE_V>();
            Adds(uA, uB, (float)(37.75f), 256);
            break;
        }

        case 13: {
            Adds(uT, uA, (float)(14.25f), 256);
            PipeBarrier<PIPE_V>();
            Muls(uB, uT, (float)(7.5f), 256);
            PipeBarrier<PIPE_V>();
            Maxs(uT, uB, (float)(-14.0f), 256);
            PipeBarrier<PIPE_V>();
            Mins(uB, uT, (float)(23.0f), 256);
            PipeBarrier<PIPE_V>();
            Add(uT, uB, uA, 256);
            PipeBarrier<PIPE_V>();
            Mul(uA, uT, uB, 256);
            PipeBarrier<PIPE_V>();
            Sub(uB, uA, uT, 256);
            PipeBarrier<PIPE_V>();
            Adds(uA, uB, (float)(40.75f), 256);
            break;
        }

        case 14: {
            Adds(uT, uA, (float)(15.25f), 256);
            PipeBarrier<PIPE_V>();
            Muls(uB, uT, (float)(1.5f), 256);
            PipeBarrier<PIPE_V>();
            Maxs(uT, uB, (float)(-15.0f), 256);
            PipeBarrier<PIPE_V>();
            Mins(uB, uT, (float)(24.0f), 256);
            PipeBarrier<PIPE_V>();
            Add(uT, uB, uA, 256);
            PipeBarrier<PIPE_V>();
            Mul(uA, uT, uB, 256);
            PipeBarrier<PIPE_V>();
            Sub(uB, uA, uT, 256);
            PipeBarrier<PIPE_V>();
            Adds(uA, uB, (float)(43.75f), 256);
            break;
        }

        case 15: {
            Adds(uT, uA, (float)(16.25f), 256);
            PipeBarrier<PIPE_V>();
            Muls(uB, uT, (float)(2.5f), 256);
            PipeBarrier<PIPE_V>();
            Maxs(uT, uB, (float)(-16.0f), 256);
            PipeBarrier<PIPE_V>();
            Mins(uB, uT, (float)(25.0f), 256);
            PipeBarrier<PIPE_V>();
            Add(uT, uB, uA, 256);
            PipeBarrier<PIPE_V>();
            Mul(uA, uT, uB, 256);
            PipeBarrier<PIPE_V>();
            Sub(uB, uA, uT, 256);
            PipeBarrier<PIPE_V>();
            Adds(uA, uB, (float)(46.75f), 256);
            break;
        }
        default: break;
    }
    SetFlag<HardEvent::V_MTE3>(EVENT_ID0); WaitFlag<HardEvent::V_MTE3>(EVENT_ID0);
    DataCopyPad(gD, uA.ReinterpretCast<uint8_t>(), DataCopyExtParams{1, 32, 0, 0, 0});
}

// Fast-path matched payload inside big_switch (sel=0 -> executes 1 branch after huge switch dispatch)
// Also test cold-bypass: sel=99 hits early return inside the huge >4KB function!
