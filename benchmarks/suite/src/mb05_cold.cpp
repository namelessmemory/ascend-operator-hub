
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
#include <cstdlib>
using namespace AscendC;

extern "C" __global__ __aicore__ void mb05_dc(GM_ADDR src, GM_ADDR dst, uint32_t total_bytes) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t bid = GetBlockIdx(), bnum = GetBlockNum();
    uint32_t total_blocks32 = (total_bytes + 31u) / 32u;
    uint32_t per = (total_blocks32 + bnum - 1u) / bnum;
    uint32_t b0 = bid * per;
    if (b0 >= total_blocks32) return;
    uint32_t bc = total_blocks32 - b0;
    if (bc > per) bc = per;
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 65536);
    auto ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, total_bytes);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, total_bytes);
    for (uint32_t off = 0; off < bc * 32u; off += 65536u) {
        uint32_t len = bc * 32u - off; if (len > 65536u) len = 65536u;
        DataCopy(ub, gS[b0 * 32u + off], len);
        SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
        DataCopy(gD[b0 * 32u + off], ub, len);
        SetFlag<HardEvent::MTE3_MTE2>(EVENT_ID0); WaitFlag<HardEvent::MTE3_MTE2>(EVENT_ID0);
    }
}

extern "C" __global__ __aicore__ void mb05_dcp(GM_ADDR src, GM_ADDR dst, uint32_t total_bytes) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t bid = GetBlockIdx(), bnum = GetBlockNum();
    uint32_t per = ((total_bytes + bnum - 1u) / bnum + 31u) & ~31u;
    if (per == 0) per = 32;
    uint32_t off0 = bid * per;
    if (off0 >= total_bytes) return;
    uint32_t tot = total_bytes - off0; if (tot > per) tot = per;
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 65536);
    auto ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, total_bytes);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, total_bytes);
    DataCopyPadExtParams<uint8_t> pad{false, 0, 0, 0};
    for (uint32_t off = 0; off < tot; off += 65536u) {
        uint32_t len = tot - off; if (len > 65536u) len = 65536u;
        DataCopyPad(ub, gS[off0 + off], DataCopyExtParams{1, len, 0, 0, 0}, pad);
        SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
        DataCopyPad(gD[off0 + off], ub, DataCopyExtParams{1, len, 0, 0, 0});
        SetFlag<HardEvent::MTE3_MTE2>(EVENT_ID0); WaitFlag<HardEvent::MTE3_MTE2>(EVENT_ID0);
    }
}

int main(int argc, char** argv) {
    if (argc >= 3) {
        // Independent cold-start mode: <bytes> <bd>
        uint32_t sz = (uint32_t)strtoul(argv[1], nullptr, 10);
        uint32_t bd = (uint32_t)strtoul(argv[2], nullptr, 10);
        aclInit(nullptr); aclrtSetDevice(0);
        aclrtStream s = nullptr; aclrtCreateStream(&s);
        uint8_t *dS=nullptr, *dD=nullptr;
        aclrtMalloc((void**)&dS, sz + 512, ACL_MEM_MALLOC_HUGE_FIRST);
        aclrtMalloc((void**)&dD, sz + 512, ACL_MEM_MALLOC_HUGE_FIRST);
        aclrtEvent e0[16], e1[16];
        for (int i=0;i<16;++i) { aclrtCreateEvent(&e0[i]); aclrtCreateEvent(&e1[i]); }
        for (int i=0;i<16;++i) {
            aclrtRecordEvent(e0[i], s);
            mb05_dcp<<<bd, nullptr, s>>>(dS, dD, sz);
            aclrtRecordEvent(e1[i], s);
            aclrtSynchronizeStream(s);
        }
        printf("COLD_US");
        for (int i=0;i<16;++i) {
            float ms = 0.0f;
            aclrtEventElapsedTime(&ms, e0[i], e1[i]);
            printf(" %.3f", ms * 1000.0f);
            aclrtDestroyEvent(e0[i]); aclrtDestroyEvent(e1[i]);
        }
        printf("\n");
        aclrtFree(dS); aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
        return 0;
    }
    // Fix mode: clean 32B bd={1,2,4} NO stray verification kernel!
    const int bds[] = {1, 2, 4};
    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS=nullptr, *dD=nullptr;
    aclrtMalloc((void**)&dS, 4096, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, 4096, ACL_MEM_MALLOC_HUGE_FIRST);
    for (int bd : bds) {
        for (int i=0;i<16;++i) { mb05_dc<<<bd, nullptr, s>>>(dS, dD, 32); aclrtSynchronizeStream(s); }
        for (int i=0;i<16;++i) { mb05_dcp<<<bd, nullptr, s>>>(dS, dD, 32); aclrtSynchronizeStream(s); }
    }
    aclrtFree(dS); aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
