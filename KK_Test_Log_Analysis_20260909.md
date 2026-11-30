# KK 离线测试日志分析报告

**分析日志路径**: `D:\kunlun\logs\kk_run\20260909_174921\kklog`  
**分析时间**: 2026-09-10  
**KK版本**: 3.3.2  
**DUT信息**: J44 (Huaqin), Intel Xeon D-1533N, 12核, 16GB内存

---

## 一、总体结果

| 项目 | 数量 |
|------|------|
| 总测试项 | 21 |
| PASS | 20 |
| FAIL | 1 |
| 通过率 | 95.2% |

**最终结果**: FAIL  
**失败原因**: `Bulid Alimemreg FAIL, Pls Check The Kernel Module Complile Environment!`

---

## 二、正常执行且有实际测试输出的测试项 (8项)

| 序号 | 测试项 | 结果 | 耗时 | 日志行数 | 说明 |
|------|--------|------|------|----------|------|
| 1 | CpuPerfTest | PASS | 2m23s | 66行 | CPU性能测试(pi计算), 每核计算时间~23.5s, 结果正常 |
| 2 | CpuCTCStressTest | PASS | 5m23s | 34行 | CPU压力测试(Linpack浮点运算), 执行正常 |
| 3 | MemPerfTest | PASS | 3m51s | 55行 | 内存带宽测试(stream), Multi带宽24413-28121 MB/s |
| 4 | StoragePerfTest | PASS | 10m21s | 134行 | 存储性能测试(fio), SSD随机读92066 IOPS/写26283 IOPS |
| 5 | StorageStressTest | PASS | 10m36s | 106行 | 存储压力测试(fio randrw), 持续60轮, 结果正常 |
| 6 | DynamicStress | PASS | 5m59s | 5行 | 动态压力测试(kingkong_sqrt), 3轮60秒 |
| 7 | SinePowerStress | PASS | 30m01s | 62行 | 正弦功耗压力测试, 28轮CPU压力(1-8核递增递减) |
| 8 | SystemInfo | PASS | - | - | 系统信息采集, 正常 |

---

## 三、硬件未检测到但结果为PASS的测试项 (12项)

这些测试项因DUT上**未安装对应硬件**而跳过执行, 测试逻辑设计为硬件不存在时返回PASS, 属于**预期行为**。

| 序号 | 测试项 | 检测方式 | 跳过原因 | 日志行数 |
|------|--------|----------|----------|----------|
| 1 | AEPFioStress | ndctl/lsblk pmem | NO AEP devices detected | 11行 |
| 2 | AEPPerfTest | ndctl/lsblk pmem | NO AEP devices detected | 10行 |
| 3 | AntCardPerfTest | lspci 1ded:8101 | No Antcard detected | 6行 |
| 4 | AntCardStressTest | lspci 1ded:8101 | No Antcard detected | 6行 |
| 5 | DecoderStressTest | lspci 1d82:0202 | No decoder detected | 4行 |
| 6 | FaasCardTest | lspci 1ded:8104 | NO FAAS devices detected | 3行 |
| 7 | FpgaPerfTest | lspci 1DED:1000/1F00/1020 | No FPGA detected | 12行 |
| 8 | FpgaStressTest | lspci 1DED:1000/1F00/1020 | No FPGA detected | (与FpgaPerfTest共用检测) |
| 9 | GpuStressTest | lspci nvidia | unable to detect GPU device | 6行 |
| 10 | IPUStressTest | lspci | No IPU device | 3行 |
| 11 | NpuStressTest | lspci 1ded:6000 | No NPU devices | 13行 |
| 12 | Moc2StressTest | 设备检查 | No Moc Device Found | 3行 |

### 附加说明

| 测试项 | 结果 | 特殊说明 |
|--------|------|----------|
| OEMMocPCIe | PASS | "This TestCase not suit Moc1.5, Skip Stress!" - 该用例不适用于MOC1.5, 已跳过 |

---

## 四、FAIL测试项详细分析

### MemStressTest (FAIL)

**测试目的**: 内存压力测试 (alimemreg内核模块)

**失败原因**: 内核模块编译环境缺失

**详细日志**:
```
2017-01-01 06:09:34: Check Kernel version
2017-01-01 06:09:34: /home/kk/kingkong_3.3.2/tools/Memory/Mem_Stress/intel/alimemtestsuit/alimemreg/4.19.91-009.ali4000.alios7.x86_64
2017-01-01 06:09:34: Do not Support Kernel Version 4.19.91-009.ali4000.alios7.x86_64, Try To Build.
2017-01-01 06:09:34: make -C /lib/modules/4.19.91-009.ali4000.alios7.x86_64/build M=... src
2017-01-01 06:09:34: make: *** /lib/modules/4.19.91-009.ali4000.alios7.x86_64/build: No such file or directory.  Stop.
2017-01-01 06:09:39: Thread is not alive
2017-01-01 06:09:39: Test Stoped
2017-01-01 06:09:44: MemStressTest FAIL
```

**根因分析**:
- DUT系统内核版本: `4.19.91-009.ali4000.alios7.x86_64`
- alimemreg内核模块不支持当前内核版本, 需要现场编译
- 编译失败: `/lib/modules/4.19.91-009.ali4000.alios7.x86_64/build` 目录不存在
- 该目录通常是kernel-devel/kernel-headers包安装后的符号链接

**解决方案**:
1. 安装kernel-devel或kernel-headers包: `yum install kernel-devel-$(uname -r)`
2. 或确认`/lib/modules/$(uname -r)/build`符号链接是否存在并指向正确的内核源码树

---

## 五、时间线分析

| 测试项 | 开始时间 | 结束时间 | 耗时 |
|--------|----------|----------|------|
| CpuPerfTest | 05:41:12 | 05:43:35 | 2m23s |
| MemPerfTest | 05:43:42 | 05:47:33 | 3m51s |
| StorageStressTest | 05:47:59 | 05:58:35 | 10m36s |
| StoragePerfTest | 05:58:54 | 06:09:15 | 10m21s |
| MemStressTest | 06:09:34 | 06:09:39 | 5s (失败) |
| DynamicStress | 06:09:34 | 06:15:34 | 6m00s |
| CpuCTCStressTest | 06:15:35 | 06:20:58 | 5m23s |
| 其他硬件检测项 | 06:21:05 | 06:25:10 | ~4m (快速跳过) |
| SinePowerStress | 06:25:10 | 06:55:11 | 30m01s |
| **总测试时间** | **05:40:47** | **06:55:52** | **1h15m05s** |

---

## 六、结论与建议

### 正常项
1. CPU性能/压力测试正常, 结果符合预期
2. 内存性能测试正常, 带宽数据合理
3. 存储性能/压力测试正常, SSD IOPS数据合理
4. 动态压力测试和正弦功耗压力测试正常

### 需关注项
1. **MemStressTest FAIL**: 需在DUT上安装kernel-devel包解决内核模块编译问题
2. **硬件跳过项**: 12项硬件检测跳过为**预期行为**, DUT未安装AEP/AntCard/FPGA/GPU/NPU/FAAS/IPU/MOC等硬件
3. **OEMMocPCIe**: 该用例不适用MOC1.5, 已正确跳过

### 建议
1. 优先解决MemStressTest的内核模块编译环境问题
2. 如需测试MOC2.0, 需切换到MOC2.0 KK包(当前为MOC1.5兼容模式)
3. 后续可考虑增加对"硬件未检测到"测试项的分类标记, 便于区分"跳过"和"实际测试通过"
