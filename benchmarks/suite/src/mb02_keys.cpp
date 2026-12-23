
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdlib>
using namespace AscendC;

template <int K>
__aicore__ inline void copy_key_0(GM_ADDR src, GM_ADDR dst) {
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 256);
    LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, 64);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, 64);
    volatile uint32_t tag = K * 17 + 3;
    DataCopyExtParams p{1, 32, 0, 0, 0};
    DataCopyPadExtParams<uint8_t> pad{false, 0, 0, 0};
    DataCopyPad(ub, gS, p, pad);
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    DataCopyPad(gD, ub, p);
    if (tag == 999999) ((__gm__ uint32_t*)dst)[0] = tag;
}
extern "C" __global__ __aicore__ void mb02_fn_0(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    copy_key_0<0>(src, dst);
}
template <int K>
__aicore__ inline void copy_key_1(GM_ADDR src, GM_ADDR dst) {
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 256);
    LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, 64);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, 64);
    volatile uint32_t tag = K * 17 + 3;
    DataCopyExtParams p{1, 32, 0, 0, 0};
    DataCopyPadExtParams<uint8_t> pad{false, 0, 0, 0};
    DataCopyPad(ub, gS, p, pad);
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    DataCopyPad(gD, ub, p);
    if (tag == 999999) ((__gm__ uint32_t*)dst)[0] = tag;
}
extern "C" __global__ __aicore__ void mb02_fn_1(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    copy_key_1<1>(src, dst);
}
template <int K>
__aicore__ inline void copy_key_2(GM_ADDR src, GM_ADDR dst) {
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 256);
    LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, 64);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, 64);
    volatile uint32_t tag = K * 17 + 3;
    DataCopyExtParams p{1, 32, 0, 0, 0};
    DataCopyPadExtParams<uint8_t> pad{false, 0, 0, 0};
    DataCopyPad(ub, gS, p, pad);
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    DataCopyPad(gD, ub, p);
    if (tag == 999999) ((__gm__ uint32_t*)dst)[0] = tag;
}
extern "C" __global__ __aicore__ void mb02_fn_2(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    copy_key_2<2>(src, dst);
}
template <int K>
__aicore__ inline void copy_key_3(GM_ADDR src, GM_ADDR dst) {
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 256);
    LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, 64);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, 64);
    volatile uint32_t tag = K * 17 + 3;
    DataCopyExtParams p{1, 32, 0, 0, 0};
    DataCopyPadExtParams<uint8_t> pad{false, 0, 0, 0};
    DataCopyPad(ub, gS, p, pad);
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    DataCopyPad(gD, ub, p);
    if (tag == 999999) ((__gm__ uint32_t*)dst)[0] = tag;
}
extern "C" __global__ __aicore__ void mb02_fn_3(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    copy_key_3<3>(src, dst);
}
template <int K>
__aicore__ inline void copy_key_4(GM_ADDR src, GM_ADDR dst) {
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 256);
    LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, 64);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, 64);
    volatile uint32_t tag = K * 17 + 3;
    DataCopyExtParams p{1, 32, 0, 0, 0};
    DataCopyPadExtParams<uint8_t> pad{false, 0, 0, 0};
    DataCopyPad(ub, gS, p, pad);
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    DataCopyPad(gD, ub, p);
    if (tag == 999999) ((__gm__ uint32_t*)dst)[0] = tag;
}
extern "C" __global__ __aicore__ void mb02_fn_4(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    copy_key_4<4>(src, dst);
}
template <int K>
__aicore__ inline void copy_key_5(GM_ADDR src, GM_ADDR dst) {
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 256);
    LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, 64);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, 64);
    volatile uint32_t tag = K * 17 + 3;
    DataCopyExtParams p{1, 32, 0, 0, 0};
    DataCopyPadExtParams<uint8_t> pad{false, 0, 0, 0};
    DataCopyPad(ub, gS, p, pad);
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    DataCopyPad(gD, ub, p);
    if (tag == 999999) ((__gm__ uint32_t*)dst)[0] = tag;
}
extern "C" __global__ __aicore__ void mb02_fn_5(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    copy_key_5<5>(src, dst);
}
template <int K>
__aicore__ inline void copy_key_6(GM_ADDR src, GM_ADDR dst) {
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 256);
    LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, 64);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, 64);
    volatile uint32_t tag = K * 17 + 3;
    DataCopyExtParams p{1, 32, 0, 0, 0};
    DataCopyPadExtParams<uint8_t> pad{false, 0, 0, 0};
    DataCopyPad(ub, gS, p, pad);
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    DataCopyPad(gD, ub, p);
    if (tag == 999999) ((__gm__ uint32_t*)dst)[0] = tag;
}
extern "C" __global__ __aicore__ void mb02_fn_6(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    copy_key_6<6>(src, dst);
}
template <int K>
__aicore__ inline void copy_key_7(GM_ADDR src, GM_ADDR dst) {
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 256);
    LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, 64);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, 64);
    volatile uint32_t tag = K * 17 + 3;
    DataCopyExtParams p{1, 32, 0, 0, 0};
    DataCopyPadExtParams<uint8_t> pad{false, 0, 0, 0};
    DataCopyPad(ub, gS, p, pad);
    SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
    DataCopyPad(gD, ub, p);
    if (tag == 999999) ((__gm__ uint32_t*)dst)[0] = tag;
}
extern "C" __global__ __aicore__ void mb02_fn_7(GM_ADDR src, GM_ADDR dst) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    copy_key_7<7>(src, dst);
}

extern "C" __global__ __aicore__ void mb02_merged_sw(GM_ADDR src, GM_ADDR dst, int sel) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    switch (sel) {
        case 0: copy_key_0<0>(src, dst); break;
        case 1: { volatile uint64_t a=1; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 2: { volatile uint64_t a=2; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 3: { volatile uint64_t a=3; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 4: { volatile uint64_t a=4; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 5: { volatile uint64_t a=5; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 6: { volatile uint64_t a=6; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 7: { volatile uint64_t a=7; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 8: { volatile uint64_t a=8; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 9: { volatile uint64_t a=9; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 10: { volatile uint64_t a=10; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 11: { volatile uint64_t a=11; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 12: { volatile uint64_t a=12; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 13: { volatile uint64_t a=13; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 14: { volatile uint64_t a=14; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 15: { volatile uint64_t a=15; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 16: { volatile uint64_t a=16; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 17: { volatile uint64_t a=17; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 18: { volatile uint64_t a=18; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 19: { volatile uint64_t a=19; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 20: { volatile uint64_t a=20; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 21: { volatile uint64_t a=21; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 22: { volatile uint64_t a=22; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 23: { volatile uint64_t a=23; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 24: { volatile uint64_t a=24; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 25: { volatile uint64_t a=25; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 26: { volatile uint64_t a=26; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 27: { volatile uint64_t a=27; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 28: { volatile uint64_t a=28; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 29: { volatile uint64_t a=29; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 30: { volatile uint64_t a=30; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
case 31: { volatile uint64_t a=31; for(int q=0;q<6;++q) a=a*131+q; if(a==123456789) ((__gm__ uint64_t*)dst)[0]=a; copy_key_0<0>(src,dst); break; }
        default: copy_key_0<0>(src, dst); break;
    }
}
int main(int argc, char** argv) {
    int sel = argc > 1 ? atoi(argv[1]) : 0;
    int rot = argc > 2 ? atoi(argv[2]) : 0;
    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS=nullptr, *dD=nullptr;
    aclrtMalloc((void**)&dS, 512, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, 512, ACL_MEM_MALLOC_HUGE_FIRST);
    for (int i = 0; i < 16; ++i) {
        int k = rot ? (i % 5) : sel;
        if (k == -1) mb02_merged_sw<<<1, nullptr, s>>>(dS, dD, 0);
        if (k == 0) mb02_fn_0<<<1, nullptr, s>>>(dS, dD);
        else if (k == 1) mb02_fn_1<<<1, nullptr, s>>>(dS, dD);else if (k == 2) mb02_fn_2<<<1, nullptr, s>>>(dS, dD);else if (k == 3) mb02_fn_3<<<1, nullptr, s>>>(dS, dD);else if (k == 4) mb02_fn_4<<<1, nullptr, s>>>(dS, dD);else if (k == 5) mb02_fn_5<<<1, nullptr, s>>>(dS, dD);else if (k == 6) mb02_fn_6<<<1, nullptr, s>>>(dS, dD);else if (k == 7) mb02_fn_7<<<1, nullptr, s>>>(dS, dD);
        aclrtSynchronizeStream(s);
    }
    aclrtFree(dS); aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
