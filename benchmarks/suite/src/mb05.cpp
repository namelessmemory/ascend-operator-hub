
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
#include <cstring>
using namespace AscendC;

constexpr uint32_t TILE = 65536;

extern "C" __global__ __aicore__ void mb05_dc(GM_ADDR src, GM_ADDR dst, uint32_t total) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t bid = GetBlockIdx(), bnum = GetBlockNum();
    uint32_t blocks = total / 32;
    uint32_t per = (blocks + bnum - 1) / bnum;
    uint32_t s_blk = bid * per;
    if (s_blk >= blocks) return;
    uint32_t n_blk = blocks - s_blk; if (n_blk > per) n_blk = per;
    uint32_t off = s_blk * 32, len = n_blk * 32;
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, TILE);
    LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src + off, len);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst + off, len);
    for (uint32_t pos = 0; pos < len; pos += TILE) {
        uint32_t c = (len - pos > TILE) ? TILE : (len - pos);
        DataCopy(ub, gS[pos], c);
        SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
        DataCopy(gD[pos], ub, c);
        SetFlag<HardEvent::MTE3_MTE2>(EVENT_ID0); WaitFlag<HardEvent::MTE3_MTE2>(EVENT_ID0);
    }
}

extern "C" __global__ __aicore__ void mb05_dcp(GM_ADDR src, GM_ADDR dst, uint32_t total) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t bid = GetBlockIdx(), bnum = GetBlockNum();
    uint32_t chunk = (total + bnum - 1) / bnum;
    chunk = (chunk + 31) & ~31u;
    uint32_t off = bid * chunk;
    if (off >= total) return;
    uint32_t len = total - off; if (len > chunk) len = chunk;
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, TILE);
    LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src + off, len);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst + off, len);
    DataCopyPadExtParams<uint8_t> pad{false, 0, 0, 0};
    for (uint32_t pos = 0; pos < len; pos += TILE) {
        uint32_t c = (len - pos > TILE) ? TILE : (len - pos);
        DataCopyExtParams p{1, c, 0, 0, 0};
        DataCopyPad(ub, gS[pos], p, pad);
        SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
        DataCopyPad(gD[pos], ub, p);
        SetFlag<HardEvent::MTE3_MTE2>(EVENT_ID0); WaitFlag<HardEvent::MTE3_MTE2>(EVENT_ID0);
    }
}

int main(int argc, char** argv) {
    bool do_verify = (argc > 1 && strcmp(argv[1], "--verify") == 0);
    const uint32_t sizes[] = {32, 256, 1024, 4096, 16384, 32768, 65536, 98304, 131072, 262144, 524288, 1048576, 2097152, 4194304, 16777216, 67108864};
    const int bds[] = {1, 2, 4, 8, 12, 16, 20, 40};
    const uint32_t max_sz = 67108864;
    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS=nullptr, *dD=nullptr;
    aclrtMalloc((void**)&dS, max_sz + 512, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, max_sz + 512, ACL_MEM_MALLOC_HUGE_FIRST);
    int ok = 1;
    if (do_verify) {
        // Optional bitwise verify on odd 1027B (kept separate from profiling sweep to avoid contaminating row 0!)
        uint8_t *hS = new uint8_t[1048576 + 512];
        uint8_t *hD = new uint8_t[1048576 + 512];
        for (uint32_t i=0;i<1048576+512;++i) hS[i] = (uint8_t)((i*73+19)&0xFF);
        memset(hD, 0xA5, 1048576 + 512);
        aclrtMemcpy(dS, 1048576+512, hS, 1048576+512, ACL_MEMCPY_HOST_TO_DEVICE);
        aclrtMemcpy(dD, 1048576+512, hD, 1048576+512, ACL_MEMCPY_HOST_TO_DEVICE);
        mb05_dcp<<<40, nullptr, s>>>(dS, dD, 1027); aclrtSynchronizeStream(s);
        aclrtMemcpy(hD, 1027+256, dD, 1027+256, ACL_MEMCPY_DEVICE_TO_HOST);
        for (uint32_t i=0;i<1027;++i) if (hD[i]!=hS[i]) ok=0;
        for (uint32_t i=1027;i<1027+256;++i) if (hD[i]!=0xA5) ok=0;
        printf("MB05_VERIFY_ODD1027=%s\n", ok ? "PASS" : "FAIL");
        delete[] hS; delete[] hD;
        aclrtFree(dS); aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
        return ok ? 0 : 2;
    }

    for (uint32_t sz : sizes) {
        for (int bd : bds) {
            for (int i=0;i<16;++i) { mb05_dc<<<bd, nullptr, s>>>(dS, dD, sz); aclrtSynchronizeStream(s); }
            for (int i=0;i<16;++i) { mb05_dcp<<<bd, nullptr, s>>>(dS, dD, sz); aclrtSynchronizeStream(s); }
        }
    }
    // Also odd-byte unaligned DataCopyPad sweep at b=40
    const uint32_t odds[] = {33, 259, 4099, 65539, 1048579};
    for (uint32_t sz : odds) {
        for (int i=0;i<16;++i) { mb05_dcp<<<40, nullptr, s>>>(dS, dD, sz); aclrtSynchronizeStream(s); }
    }
    aclrtFree(dS); aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return ok ? 0 : 2;
}
