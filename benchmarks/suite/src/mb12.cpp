
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
using namespace AscendC;

extern "C" __global__ __aicore__ void mb12_row_split(GM_ADDR src, GM_ADDR dst, uint32_t n, uint32_t rows, uint32_t w) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t bid = GetBlockIdx(), bnum = GetBlockNum();
    uint32_t rpb = (rows + bnum - 1) / bnum;
    uint32_t r0 = bid * rpb; if (r0 >= rows) return;
    uint32_t rc = rows - r0; if (rc > rpb) rc = rpb;
    uint32_t stride = n * w;
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 65536);
    auto ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, (uint64_t)rows * stride);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, (uint64_t)rows * stride);
    DataCopyPadExtParams<uint8_t> pad{false, 0, 0, 0};
    uint32_t bytes = rc * stride;
    for (uint32_t pos = 0; pos < bytes; pos += 65536) {
        uint32_t c = (bytes - pos > 65536) ? 65536 : (bytes - pos);
        DataCopyPad(ub, gS[(uint64_t)r0 * stride + pos], DataCopyExtParams{1, c, 0, 0, 0}, pad);
        SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
        DataCopyPad(gD[(uint64_t)r0 * stride + pos], ub, DataCopyExtParams{1, c, 0, 0, 0});
        SetFlag<HardEvent::MTE3_MTE2>(EVENT_ID0); WaitFlag<HardEvent::MTE3_MTE2>(EVENT_ID0);
    }
}

extern "C" __global__ __aicore__ void mb12_col_split(GM_ADDR src, GM_ADDR dst, uint32_t n, uint32_t rows, uint32_t w) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t bid = GetBlockIdx(), bnum = GetBlockNum();
    uint32_t npb = (n + bnum - 1) / bnum;
    uint32_t n0 = bid * npb; if (n0 >= n) return;
    uint32_t nc = n - n0; if (nc > npb) nc = npb;
    uint32_t seg = nc * w;
    uint32_t stride = n * w;
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 65536);
    auto ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, (uint64_t)rows * stride);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, (uint64_t)rows * stride);
    DataCopyPadExtParams<uint8_t> pad{false, 0, 0, 0};
    uint32_t gap = stride - seg;
    uint32_t max_r = 65536 / (((seg + 31u) & ~31u) ? ((seg + 31u) & ~31u) : 32);
    if (max_r == 0) max_r = 1;
    for (uint32_t r = 0; r < rows; r += max_r) {
        uint32_t rc = (rows - r > max_r) ? max_r : (rows - r);
        DataCopyPad(ub, gS[(uint64_t)r * stride + n0 * w], DataCopyExtParams{(uint16_t)rc, seg, gap, 0, 0}, pad);
        SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
        DataCopyPad(gD[(uint64_t)r * stride + n0 * w], ub, DataCopyExtParams{(uint16_t)rc, seg, 0, gap, 0});
        SetFlag<HardEvent::MTE3_MTE2>(EVENT_ID0); WaitFlag<HardEvent::MTE3_MTE2>(EVENT_ID0);
    }
}

int main() {
    struct Cfg { uint32_t n, rows, w; };
    Cfg cfgs[] = {
        {64, 16, 6},    // 6 KB
        {64, 256, 8},   // 128 KB
        {64, 256, 64},  // 1 MB
        {32, 3072, 16}, // 1.5 MB
        {128, 64, 64},  // 512 KB
    };
    const int bds[] = {1, 4, 8, 16, 40};
    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS=nullptr, *dD=nullptr;
    aclrtMalloc((void**)&dS, 8388608, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, 8388608, ACL_MEM_MALLOC_HUGE_FIRST);
    for (auto& c : cfgs) {
        for (int bd : bds) {
            for (int i=0;i<16;++i) { mb12_row_split<<<bd,nullptr,s>>>(dS, dD, c.n, c.rows, c.w); aclrtSynchronizeStream(s); }
            for (int i=0;i<16;++i) { mb12_col_split<<<bd,nullptr,s>>>(dS, dD, c.n, c.rows, c.w); aclrtSynchronizeStream(s); }
        }
    }
    aclrtFree(dS); aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
