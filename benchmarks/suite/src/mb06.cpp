
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
using namespace AscendC;

constexpr uint32_t MAX_UB = 163840;

extern "C" __global__ __aicore__ void mb06_mte2(GM_ADDR src, GM_ADDR sink, uint32_t bcount, uint32_t blen, uint32_t stride, uint32_t is_pad) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t bid = GetBlockIdx(), bnum = GetBlockNum();
    uint32_t rows_per = (bcount + bnum - 1) / bnum;
    uint32_t r0 = bid * rows_per;
    if (r0 >= bcount) return;
    uint32_t r_cnt = bcount - r0; if (r_cnt > rows_per) r_cnt = rows_per;
    uint32_t gm_row_stride = blen + stride;
    uint32_t aligned_row = ((blen + (is_pad ? 26u : 0u)) + 31u) & ~31u;
    uint32_t max_rows_ub = MAX_UB / (aligned_row > 0 ? aligned_row : 32);
    if (max_rows_ub == 0) max_rows_ub = 1;
    if (max_rows_ub > 4095) max_rows_ub = 4095;
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, MAX_UB);
    LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS; gS.SetGlobalBuffer((__gm__ uint8_t*)src + (uint64_t)r0 * gm_row_stride, (uint64_t)r_cnt * gm_row_stride);
    DataCopyPadExtParams<uint8_t> pad{(bool)is_pad, (uint8_t)(is_pad ? 6 : 0), (uint8_t)(is_pad ? 20 : 0), 0};
    for (uint32_t done = 0; done < r_cnt; done += max_rows_ub) {
        uint32_t c = (r_cnt - done > max_rows_ub) ? max_rows_ub : (r_cnt - done);
        DataCopyExtParams p{(uint16_t)c, blen, stride, 0, 0};
        DataCopyPad(ub, gS[(uint64_t)done * gm_row_stride], p, pad);
        SetFlag<HardEvent::MTE2_S>(EVENT_ID0); WaitFlag<HardEvent::MTE2_S>(EVENT_ID0);
    }
    if (bid == 0) ((__gm__ uint8_t*)sink)[0] = ub.GetValue(0);
}

extern "C" __global__ __aicore__ void mb06_mte3(GM_ADDR dst, uint32_t bcount, uint32_t blen, uint32_t stride) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t bid = GetBlockIdx(), bnum = GetBlockNum();
    uint32_t rows_per = (bcount + bnum - 1) / bnum;
    uint32_t r0 = bid * rows_per;
    if (r0 >= bcount) return;
    uint32_t r_cnt = bcount - r0; if (r_cnt > rows_per) r_cnt = rows_per;
    uint32_t gm_row_stride = blen + stride;
    uint32_t aligned_row = (blen + 31u) & ~31u;
    uint32_t max_rows_ub = MAX_UB / (aligned_row > 0 ? aligned_row : 32);
    if (max_rows_ub == 0) max_rows_ub = 1;
    if (max_rows_ub > 4095) max_rows_ub = 4095;
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, MAX_UB);
    LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gD; gD.SetGlobalBuffer((__gm__ uint8_t*)dst + (uint64_t)r0 * gm_row_stride, (uint64_t)r_cnt * gm_row_stride);
    for (uint32_t done = 0; done < r_cnt; done += max_rows_ub) {
        uint32_t c = (r_cnt - done > max_rows_ub) ? max_rows_ub : (r_cnt - done);
        DataCopyExtParams p{(uint16_t)c, blen, 0, stride, 0};
        DataCopyPad(gD[(uint64_t)done * gm_row_stride], ub, p);
        SetFlag<HardEvent::MTE3_S>(EVENT_ID0); WaitFlag<HardEvent::MTE3_S>(EVENT_ID0);
    }
}

extern "C" __global__ __aicore__ void mb06_1d_mte2(GM_ADDR src, GM_ADDR sink, uint32_t total) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t bid = GetBlockIdx(), bnum = GetBlockNum();
    uint32_t chunk = ((total + bnum - 1) / bnum + 31u) & ~31u;
    uint32_t off = bid * chunk; if (off >= total) return;
    uint32_t len = total - off; if (len > chunk) len = chunk;
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, MAX_UB);
    LocalTensor<uint8_t> ub = buf.Get<uint8_t>();
    GlobalTensor<uint8_t> gS; gS.SetGlobalBuffer((__gm__ uint8_t*)src + off, len);
    DataCopyPadExtParams<uint8_t> pad{false, 0, 0, 0};
    for (uint32_t pos = 0; pos < len; pos += MAX_UB) {
        uint32_t c = (len - pos > MAX_UB) ? MAX_UB : (len - pos);
        DataCopyPad(ub, gS[pos], DataCopyExtParams{1, c, 0, 0, 0}, pad);
        SetFlag<HardEvent::MTE2_S>(EVENT_ID0); WaitFlag<HardEvent::MTE2_S>(EVENT_ID0);
    }
    if (bid == 0) ((__gm__ uint8_t*)sink)[0] = ub.GetValue(0);
}

int main() {
    const uint32_t totals[] = {262144, 4194304};
    const uint32_t blens[] = {4, 8, 12, 16, 24, 30, 32, 48, 60, 64, 96, 126, 128, 226, 256, 510, 512, 1024, 1798, 2048};
    const uint32_t strides[] = {0, 16, 32, 64, 256, 1024};
    aclInit(nullptr); aclrtSetDevice(0);
    aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t *dS=nullptr, *dD=nullptr;
    // max span: 4MB/4 * (4+1024) ~ 1GB -> cap rows so GM alloc <= 256MB
    aclrtMalloc((void**)&dS, 268435456, ACL_MEM_MALLOC_HUGE_FIRST);
    aclrtMalloc((void**)&dD, 256, ACL_MEM_MALLOC_HUGE_FIRST);
    for (uint32_t tot : totals) {
        for (int i=0;i<16;++i) { mb06_1d_mte2<<<40, nullptr, s>>>(dS, dD, tot); aclrtSynchronizeStream(s); }
        for (uint32_t bl : blens) {
            uint32_t bc = tot / bl;
            for (uint32_t st : strides) {
                if ((uint64_t)bc * (bl + st) > 260000000ULL) continue;
                for (int i=0;i<8;++i) { mb06_mte2<<<40, nullptr, s>>>(dS, dD, bc, bl, st, 0); aclrtSynchronizeStream(s); }
                for (int i=0;i<8;++i) { mb06_mte3<<<40, nullptr, s>>>(dS, bc, bl, st); aclrtSynchronizeStream(s); }
                if (st == 0 || st == 32) {
                    for (int i=0;i<8;++i) { mb06_mte2<<<40, nullptr, s>>>(dS, dD, bc, bl, st, 1); aclrtSynchronizeStream(s); }
                }
            }
        }
    }
    aclrtFree(dS); aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
