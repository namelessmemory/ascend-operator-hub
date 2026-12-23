
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
using namespace AscendC;

extern "C" __global__ __aicore__ void mb08_aiv_1d(GM_ADDR src, GM_ADDR dst, uint32_t total) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t bid = GetBlockIdx(), bnum = GetBlockNum();
    uint32_t chunk = ((total + bnum - 1) / bnum + 31u) & ~31u;
    uint32_t off = bid * chunk; if (off >= total) return;
    uint32_t len = total - off; if (len > chunk) len = chunk;
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 131072);
    LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src + off, len);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst + off, len);
    for (uint32_t pos = 0; pos < len; pos += 131072) {
        uint32_t c = (len - pos > 131072) ? 131072 : (len - pos);
        DataCopy(ub, gS[pos], c);
        SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
        DataCopy(gD[pos], ub, c);
        SetFlag<HardEvent::MTE3_MTE2>(EVENT_ID0); WaitFlag<HardEvent::MTE3_MTE2>(EVENT_ID0);
    }
}

extern "C" __global__ __aicore__ void mb08_aic_1d(GM_ADDR src, GM_ADDR dst, uint32_t total) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIC_ONLY);
    uint32_t bid = GetBlockIdx(), bnum = GetBlockNum();
    uint32_t chunk = ((total + bnum - 1) / bnum + 31u) & ~31u;
    uint32_t off = bid * chunk; if (off >= total) return;
    uint32_t len = total - off; if (len > chunk) len = chunk;
    TPipe pipe; TBuf<TPosition::A1> buf; pipe.InitBuffer(buf, 262144);
    LocalTensor<uint8_t> l1 = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src + off, len);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst + off, len);
    for (uint32_t pos = 0; pos < len; pos += 262144) {
        uint32_t c = (len - pos > 262144) ? 262144 : (len - pos);
        DataCopy(l1, gS[pos], c);
        SetFlag<HardEvent::MTE2_MTE1>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE1>(EVENT_ID0);
        SetFlag<HardEvent::MTE1_MTE2>(EVENT_ID0); WaitFlag<HardEvent::MTE1_MTE2>(EVENT_ID0);
    }
    if (bid == 0 && total == 32) { ((__gm__ uint64_t*)dst)[0] = 0; }
}

extern "C" __global__ __aicore__ void mb08_mix_1d(GM_ADDR src, GM_ADDR dst, uint32_t total) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_MIX_AIC_1_2);
    uint32_t half = total / 2;
    if ASCEND_IS_AIC {
        uint32_t bid = GetBlockIdx(), bnum = GetBlockNum();
        uint32_t chunk = ((half + bnum - 1) / bnum + 31u) & ~31u;
        uint32_t off = bid * chunk; if (off >= half) return;
        uint32_t len = half - off; if (len > chunk) len = chunk;
        TPipe pipe; TBuf<TPosition::A1> buf; pipe.InitBuffer(buf, 262144);
        LocalTensor<uint8_t> l1 = buf.Get<uint8_t>();
        GlobalTensor<uint8_t> gS; gS.SetGlobalBuffer((__gm__ uint8_t*)src + off, len);
        for (uint32_t pos = 0; pos < len; pos += 262144) {
            uint32_t c = (len - pos > 262144) ? 262144 : (len - pos);
            DataCopy(l1, gS[pos], c);
            SetFlag<HardEvent::MTE2_MTE1>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE1>(EVENT_ID0);
            SetFlag<HardEvent::MTE1_MTE2>(EVENT_ID0); WaitFlag<HardEvent::MTE1_MTE2>(EVENT_ID0);
        }
    }
    if ASCEND_IS_AIV {
        uint32_t bid = GetBlockIdx(), bnum = GetBlockNum() * 2;
        uint32_t chunk = ((half + bnum - 1) / bnum + 31u) & ~31u;
        uint32_t off = half + bid * chunk; if (off >= total) return;
        uint32_t len = total - off; if (len > chunk) len = chunk;
        TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 131072);
        LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
        GlobalTensor<uint8_t> gS, gD;
        gS.SetGlobalBuffer((__gm__ uint8_t*)src + off, len);
        gD.SetGlobalBuffer((__gm__ uint8_t*)dst + off, len);
        for (uint32_t pos = 0; pos < len; pos += 131072) {
            uint32_t c = (len - pos > 131072) ? 131072 : (len - pos);
            DataCopy(ub, gS[pos], c);
            SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
            DataCopy(gD[pos], ub, c);
            SetFlag<HardEvent::MTE3_MTE2>(EVENT_ID0); WaitFlag<HardEvent::MTE3_MTE2>(EVENT_ID0);
        }
    }
}

int main() {
    const uint32_t sizes[] = {32, 1048576, 16777216, 67108864};
    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS=nullptr, *dD=nullptr;
    aclrtMalloc((void**)&dS, 67108864, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, 67108864, ACL_MEM_MALLOC_HUGE_FIRST);
    for (uint32_t sz : sizes) {
        for (int i=0;i<16;++i) { mb08_aiv_1d<<<40,nullptr,s>>>(dS,dD,sz); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb08_aic_1d<<<20,nullptr,s>>>(dS,dD,sz); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb08_mix_1d<<<20,nullptr,s>>>(dS,dD,sz); aclrtSynchronizeStream(s); }
    }
    aclrtFree(dS); aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
