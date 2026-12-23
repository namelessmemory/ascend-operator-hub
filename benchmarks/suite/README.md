# Ascend 910B（DAV_2201）Ascend C++ 可复现微基准套件

本目录包含用于生成 [`benchmarks/910b4_microbench/`](../910b4_microbench/) 的全部独立 Ascend C++ 微基准源码（`src/mb01.cpp` ~ `src/mb18.cpp` 及 V11 补测文件）与零第三方依赖一键跑测脚本 `run_suite.py` / `prof_util.py`。

## 在主测机 `Ascend 910B3 + CANN 9.1.0` 或辅测机 `Ascend 910B4 + CANN 9.2.1` 上复跑

```bash
# 1. 加载目标机 CANN 环境（脚本会自动读取 $ASCEND_HOME_PATH 或 /usr/local/Ascend/cann）
source /usr/local/Ascend/cann/set_env.sh

# 2. 冒烟验证（约 15-30 秒）
python3 benchmarks/suite/run_suite.py --only MB-13,MB-14 --out-dir /tmp/mb_smoke

# 3. 运行核心自动化子集（生成 ENV_PROBE.txt 与 MB-09/13/14/16/17/18 全量 CSV）
python3 benchmarks/suite/run_suite.py --out-dir benchmarks/910b3_microbench
```

## 源码清单（`src/`）

| 文件 | 对应测试项 |
| --- | --- |
| `mb01.cpp`, `mb01_mix_aiv.cpp` | `MB-01` 空核/32B 启动矩阵与 `MIX_AIV_1_0`（`ret 107044` 复现） |
| `mb02_keys.cpp`, `mb02_dev.cpp`, `mb02_host.cpp`, `mb02_tu_k0.cpp` | `MB-02` 模板 Key 规模、真实设备端 `>3.8 KiB` 跨 2 KiB 页 `switch` 与多 `.o` 轮转 |
| `mb03.cpp`, `mb04.cpp` | `MB-03` 40 核 TilingData 广播争抢；`MB-04` `header[0]/8` vs Host 预计算 ABBA |
| `mb05.cpp`, `mb05_cold.cpp`, `mb06.cpp`, `mb07.cpp`, `mb08.cpp` | `MB-05` 1D Roofline + 独立冷启；`MB-06` 2D `DataCopyPad` 悬崖；`MB-07` UB 流水深度；`MB-08` AIV/AIC/MIX |
| `mb09.cpp`, `mb09_u8.cpp`, `mb10.cpp` | `MB-09` 8 Shape 片上重排天梯（64 行零错位）与 `u8` 字节拼缝；`MB-10` UB Bank 冲突 |
| `mb11.cpp`, `mb12.cpp`, `mb12_2d.cpp`, `mb13.cpp`, `mb14.cpp` | `MB-11` 多输入指针读取；`MB-12` 行/列组/2D 切分；`MB-13` 同步延迟表；`MB-14` 栈溢出阈值 |
| `mb15.cpp`, `mb15_unroll.cpp`, `mb16.cpp`, `mb17.cpp`, `mb17_extra.cpp`, `mb18.cpp` | `MB-15` 版本红线与 `#pragma unroll`；`MB-16` 原子 vs Workspace；`MB-17` 归约与 `WholeReduceSum` 回绕；`MB-18` False Sharing 256 B 边界 |

> **说明**：各单文件也可直接用 `bisheng -x asc --npu-arch=dav-2201 -O2 -I$ASCEND_HOME_PATH/include -L$ASCEND_HOME_PATH/lib64 -lruntime -lascendcl -lstdc++ -lm <src.cpp> -o <bin>` 独立编译并在 `msprof --aic-metrics=PipeUtilization` 下采集对照。
