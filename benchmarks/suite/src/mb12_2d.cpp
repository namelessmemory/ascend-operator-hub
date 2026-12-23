
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
using namespace AscendC;

extern "C" __global__ __aicore__ void mb12_2d_split(
    GM_ADDR src, GM_ADDR dst, uint32_t n, uint32_t rows, uint32_t w, uint32_t r_grp, uint32_t c_grp)
{
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t bid = GetBlockIdx();
    uint32_t rid = bid / c_grp;
    uint32_t cid = bid % c_grp;
    if (rid >= r_grp) return;

    uint32_t rpb = (rows + r_grp - 1u) / r_grp;
    uint32_t r0 = rid * rpb;
    if (r0 >= rows) return;
    uint32_t rc_tot = rows - r0; if (rc_tot > rpb) rc_tot = rpb;

    uint32_t npb = (n + c_grp - 1u) / c_grp;
    uint32_t n0 = cid * npb;
    if (n0 >= n) return;
    uint32_t nc = n - n0; if (nc > npb) nc = npb;

    uint32_t seg = nc * w;
    uint32_t stride = n * w;
    uint32_t gap = stride - seg;
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 65536);
    auto ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS, gD;
    gS.SetGlobalBuffer((__gm__ uint8_t*)src, (uint64_t)rows * stride);
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst, (uint64_t)rows * stride);
    DataCopyPadExtParams<uint8_t> pad{false, 0, 0, 0};
    uint32_t seg_aligned = (seg + 31u) & ~31u;
    if (seg_aligned == 0) seg_aligned = 32;
    uint32_t max_r = 65536 / seg_aligned;
    if (max_r == 0) max_r = 1;
    for (uint32_t r = 0; r < rc_tot; r += max_r) {
        uint32_t rc = (rc_tot - r > max_r) ? max_r : (rc_tot - r);
        uint64_t off = (uint64_t)(r0 + r) * stride + n0 * w;
        DataCopyPad(ub, gS[off], DataCopyExtParams{(uint16_t)rc, seg, gap, 0, 0}, pad);
        SetFlag<HardEvent::MTE2_MTE3>(EVENT_ID0); WaitFlag<HardEvent::MTE2_MTE3>(EVENT_ID0);
        DataCopyPad(gD[off], ub, DataCopyExtParams{(uint16_t)rc, seg, 0, gap, 0});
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
    struct Grid { uint32_t bd, rg, cg; };
    Grid grids[] = {{4, 2, 2}, {8, 4, 2}, {16, 4, 4}, {40, 10, 4}};
    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS=nullptr, *dD=nullptr;
    aclrtMalloc((void**)&dS, 8388608, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, 8388608, ACL_MEM_MALLOC_HUGE_FIRST);
    for (auto& c : cfgs) {
        for (auto& g : grids) {
            for (int i=0;i<16;++i) {
                mb12_2d_split<<<g.bd, nullptr, s>>>(dS, dD, c.n, c.rows, c.w, g.rg, g.cg);
                aclrtSynchronizeStream(s);
            }
        }
    }
    aclrtFree(dS); aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
