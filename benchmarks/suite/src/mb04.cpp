
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
#include <cstring>
using namespace AscendC;

__aicore__ inline void copy_bytes(GM_ADDR src, GM_ADDR dst, uint32_t bytes) {
    uint32_t bid = GetBlockIdx(), bnum = GetBlockNum();
    uint32_t chunk = (bytes + bnum - 1) / bnum;
    chunk = (chunk + 31) & ~31u;
    uint32_t off = bid * chunk;
    if (off >= bytes) return;
    uint32_t len = bytes - off; if (len > chunk) len = chunk;
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 65536);
    LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src + off, len);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst + off, len);
    for (uint32_t pos = 0; pos < len; pos += 65536) {
        uint32_t c = (len - pos > 65536) ? 65536 : (len - pos);
        DataCopyExtParams p{1, c, 0, 0, 0};
        DataCopyPadExtParams<uint8_t> pad{false, 0, 0, 0};
        DataCopyPad(ub, gS[pos], p, pad);
        SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
        DataCopyPad(gD[pos], ub, p);
        SetFlag<HardEvent::MTE3_MTE2>(EVENT_ID0); WaitFlag<HardEvent::MTE3_MTE2>(EVENT_ID0);
    }
}
extern "C" __global__ __aicore__ void mb04_ind(GM_ADDR hdr, GM_ADDR dst, uint32_t bytes) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    __gm__ uint64_t* h = (__gm__ uint64_t*)hdr;
    uint64_t ptr = *(__gm__ uint64_t*)(hdr + (h[0] / 8));
    copy_bytes((GM_ADDR)ptr, dst, bytes);
}
extern "C" __global__ __aicore__ void mb04_pre(GM_ADDR hdr, GM_ADDR dst, uint32_t bytes, uint64_t c0) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint64_t ptr = *(__gm__ uint64_t*)(hdr + (c0 >> 48));
    copy_bytes((GM_ADDR)ptr, dst, bytes);
}
int main() {
    const uint32_t sizes[] = {32, 4096, 65536, 1048576};
    const int bds[] = {1, 8, 20, 40};
    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dHdr=nullptr, *dSrc=nullptr, *dDst=nullptr;
    aclrtMalloc((void**)&dHdr, 256, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dSrc, 1048576 + 256, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dDst, 1048576 + 256, ACL_MEM_MALLOC_HUGE_FIRST);
    uint64_t hHdr[32] = {0}; hHdr[0] = 64 * 8; hHdr[8] = (uint64_t)dSrc;
    uint64_t c0 = ((uint64_t)64) << 48;
    aclrtMemcpy(dHdr, 256, hHdr, 256, ACL_MEMCPY_HOST_TO_DEVICE);
    for (uint32_t sz : sizes) {
        for (int bd : bds) {
            for (int i=0;i<16;++i) { mb04_ind<<<bd, nullptr, s>>>(dHdr, dDst, sz); aclrtSynchronizeStream(s); }
            for (int i=0;i<16;++i) { mb04_pre<<<bd, nullptr, s>>>(dHdr, dDst, sz, c0); aclrtSynchronizeStream(s); }
            for (int i=0;i<16;++i) { mb04_pre<<<bd, nullptr, s>>>(dHdr, dDst, sz, c0); aclrtSynchronizeStream(s); }
            for (int i=0;i<16;++i) { mb04_ind<<<bd, nullptr, s>>>(dHdr, dDst, sz); aclrtSynchronizeStream(s); }
        }
    }
    aclrtFree(dHdr); aclrtFree(dSrc); aclrtFree(dDst); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
