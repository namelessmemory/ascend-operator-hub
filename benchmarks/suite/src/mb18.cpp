
#include "kernel_operator.h"
#include "acl/acl.h"
#include <cstdio>
#include <cstdint>
#include <cstdlib>
using namespace AscendC;

extern "C" __global__ __aicore__ void mb18_write_stride(GM_ADDR dst, uint32_t write_bytes, uint32_t pitch_bytes, uint32_t iters) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
    uint32_t bid = GetBlockIdx();
    TPipe pipe; TBuf<TPosition::VECCALC> buf; pipe.InitBuffer(buf, 1024);
    auto ub = buf.Get<uint8_t>();
    Duplicate(ub.ReinterpretCast<uint16_t>(), (uint16_t)(bid + 1), 256);
    PipeBarrier<PIPE_ALL>();
    GlobalTensor<uint8_t> gD;
    gD.SetGlobalBuffer((__gm__ uint8_t*)dst + bid * pitch_bytes, write_bytes);
    DataCopyExtParams ext{1, write_bytes, 0, 0, 0};
    for (uint32_t it = 0; it < iters; ++it) {
        DataCopyPad(gD, ub, ext);
        PipeBarrier<PIPE_MTE3>();
    }
}

int main(int argc, char** argv) {
    uint32_t write_b = (argc > 1) ? (uint32_t)atoi(argv[1]) : 4;
    uint32_t pitch_b = (argc > 2) ? (uint32_t)atoi(argv[2]) : 4;
    uint32_t iters = 256;
    aclInit(nullptr); aclrtSetDevice(0); aclrtStream s = nullptr; aclrtCreateStream(&s);
    uint8_t* dD = nullptr;
    aclrtMalloc((void**)&dD, 40 * 2048 + 4096, ACL_MEM_MALLOC_HUGE_FIRST);
    for (int i=0;i<16;++i) {
        mb18_write_stride<<<40, nullptr, s>>>(dD, write_b, pitch_b, iters);
        aclrtSynchronizeStream(s);
    }
    printf("MB18 write=%u pitch=%u iters=%u DONE\n", write_b, pitch_b, iters);
    aclrtFree(dD); aclrtDestroyStream(s); aclrtResetDevice(0); aclFinalize();
    return 0;
}
