
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
using namespace AscendC;

template <int DEPTH, int SLOT_B, bool PER_SLOT, bool DO_VEC>
__aicore__ inline void run_pipe(GM_ADDR src, GM_ADDR dst, uint32_t total) {
    uint32_t bid = GetBlockIdx(), bnum = GetBlockNum();
    uint32_t chunk = ((total + bnum - 1) / bnum + 31u) & ~31u;
    uint32_t off = bid * chunk; if (off >= total) return;
    uint32_t len = total - off; if (len > chunk) len = chunk;
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, DEPTH * SLOT_B);
    LocalTensor<uint8_t> ub_all = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src + off, len);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst + off, len);
    uint32_t iters = (len + SLOT_B - 1) / SLOT_B;
    bool in_use[DEPTH] = {false};
    for (uint32_t it = 0; it < iters; ++it) {
        int s = it % DEPTH;
        uint32_t pos = it * SLOT_B;
        uint32_t c = (len - pos > SLOT_B) ? SLOT_B : (len - pos);
        LocalTensor<uint8_t> ub = ub_all[s * SLOT_B];
        event_t ev = PER_SLOT ? (event_t)s : EVENT_ID0;
        if (in_use[s]) { WaitFlag<HardEvent::MTE3_MTE2>(ev); }
        DataCopy(ub, gS[pos], c);
        if constexpr (DO_VEC) {
            SetFlag<HardEvent::MTE2_V>(ev); WaitFlag<HardEvent::MTE2_V>(ev);
            auto f = ub.ReinterpretCast<half>();
            Adds(f, f, (half)1.0, c / 2);
            SetFlag<HardEvent::V_MTE3>(ev); WaitFlag<HardEvent::V_MTE3>(ev);
        } else {
            SetFlag<HardEvent::MTE2_MTE3>(ev); WaitFlag<HardEvent::MTE2_MTE3>(ev);
        }
        DataCopy(gD[pos], ub, c);
        SetFlag<HardEvent::MTE3_MTE2>(ev);
        in_use[s] = true;
    }
    for (int s = 0; s < DEPTH; ++s) if (in_use[s]) WaitFlag<HardEvent::MTE3_MTE2>(PER_SLOT ? (event_t)s : EVENT_ID0);
}

#define DEF_K(TAG, D, B, P, V) \
extern "C" __global__ __aicore__ void mb07_##TAG(GM_ADDR s, GM_ADDR d, uint32_t n) { \
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY); run_pipe<D, B, P, V>(s, d, n); }

DEF_K(d1_192_f_c, 1, 196608, false, false)
DEF_K(d2_96_f_c,  2, 98304,  false, false)
DEF_K(d2_96_p_c,  2, 98304,  true,  false)
DEF_K(d2_80_p_c,  2, 81920,  true,  false)
DEF_K(d3_64_p_c,  3, 65536,  true,  false)
DEF_K(d4_48_f_c,  4, 49152,  false, false)
DEF_K(d4_48_p_c,  4, 49152,  true,  false)
DEF_K(d6_32_p_c,  6, 32768,  true,  false)
DEF_K(d1_192_f_v, 1, 196608, false, true)
DEF_K(d2_96_p_v,  2, 98304,  true,  true)
DEF_K(d3_64_p_v,  3, 65536,  true,  true)
DEF_K(d4_48_p_v,  4, 49152,  true,  true)
DEF_K(d6_32_p_v,  6, 32768,  true,  true)

int main() {
    const uint32_t sizes[] = {131072, 524288, 2097152, 16777216, 67108864};
    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS=nullptr, *dD=nullptr;
    aclrtMalloc((void**)&dS, 67108864, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, 67108864, ACL_MEM_MALLOC_HUGE_FIRST);
    for (uint32_t sz : sizes) {
        for (int i=0;i<16;++i) { mb07_d1_192_f_c<<<40,nullptr,s>>>(dS,dD,sz); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb07_d2_96_f_c<<<40,nullptr,s>>>(dS,dD,sz); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb07_d2_96_p_c<<<40,nullptr,s>>>(dS,dD,sz); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb07_d2_80_p_c<<<40,nullptr,s>>>(dS,dD,sz); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb07_d3_64_p_c<<<40,nullptr,s>>>(dS,dD,sz); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb07_d4_48_f_c<<<40,nullptr,s>>>(dS,dD,sz); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb07_d4_48_p_c<<<40,nullptr,s>>>(dS,dD,sz); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb07_d6_32_p_c<<<40,nullptr,s>>>(dS,dD,sz); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb07_d1_192_f_v<<<40,nullptr,s>>>(dS,dD,sz); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb07_d2_96_p_v<<<40,nullptr,s>>>(dS,dD,sz); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb07_d3_64_p_v<<<40,nullptr,s>>>(dS,dD,sz); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb07_d4_48_p_v<<<40,nullptr,s>>>(dS,dD,sz); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb07_d6_32_p_v<<<40,nullptr,s>>>(dS,dD,sz); aclrtSynchronizeStream(s); }
    }
    aclrtFree(dS); aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
