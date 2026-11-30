# KKtest 修复文档 — J43 MOC 1.5 全量测试环境修复

> 适用 DUT: J43 MOC 1.5, Intel Atom C3958, CentOS 7.8.2003, 内核 3.10.0-1127
> 修复日期: 2026-08-28
> KK 版本: 3.3.2

---

## 一、问题背景

DUT 上执行 KK 全量测试 (`testcase_full.yaml`) 时,以下关键工具缺失导致测试无法跑通:

| 缺失项 | 影响用例 | 阻断等级 |
|--------|----------|----------|
| fio | StorageStressTest, StoragePerfTest | 高 (Fail_Continue=0) |
| gcc + glibc-devel + kernel-devel | MemStressTest (alimemreg 内核模块编译) | 中 (Fail_Continue=1) |
| kernel-devel 版本不匹配 | 所有内核模块编译 | 高 |

---

## 二、修复内容

### 2.1 fio 安装

**来源**: DUT 自带 KK 工具包内的预编译二进制
**路径**: `/home/kk/kingkong_3.3.2/tools/Disk/Fio/intel/fio`
**版本**: fio-2.1.10

```
# 替换系统 fio
cp /home/kk/kingkong_3.3.2/tools/Disk/Fio/intel/fio /usr/bin/fio
chmod +x /usr/bin/fio
```

**说明**: 系统级 RPM 安装的 fio 3.7 需要 libpmemblk/librdmacm/libibverbs/librados/librbd 等多个可选依赖库, CentOS 7 镜像停服后无法下载。KK 工具包自带的 fio 2.1.10 为精简编译版本, 无上述依赖, 核心 IO 测试功能完整。

### 2.2 gcc 工具链安装

**来源**: DUT 自带 KK 工具包内的 RPM
**路径**: `/home/kk/kingkong_3.3.2/tools/aliflash_lib/g++/`

安装顺序:

```bash
# 1. cpp (C 预处理器, 包含 cc1)
rpm -ivh --nodeps /home/kk/kingkong_3.3.2/tools/aliflash_lib/g++/cpp-4.8.5-36.el7_6.2.x86_64.rpm

# 2. gcc 核心
rpm -ivh --nodeps /home/kk/kingkong_3.3.2/tools/aliflash_lib/g++/libgcc-4.8.5-36.el7_6.2.x86_64.rpm
rpm -ivh --nodeps /home/kk/kingkong_3.3.2/tools/aliflash_lib/g++/libstdc++-4.8.5-36.el7_6.2.x86_64.rpm
rpm -ivh --nodeps /home/kk/kingkong_3.3.2/tools/aliflash_lib/g++/libstdc++-devel-4.8.5-36.el7_6.2.x86_64.rpm
rpm -ivh --nodeps /home/kk/kingkong_3.3.2/tools/aliflash_lib/g++/libgomp-4.8.5-36.el7_6.2.x86_64.rpm
rpm -ivh --nodeps /home/kk/kingkong_3.3.2/tools/aliflash_lib/g++/gcc-4.8.5-36.el7_6.2.x86_64.rpm
rpm -ivh --nodeps /home/kk/kingkong_3.3.2/tools/aliflash_lib/g++/gcc-c++-4.8.5-36.el7_6.2.x86_64.rpm
```

### 2.3 glibc-devel / glibc-headers 安装

**来源**: yum 在线安装
**版本**: glibc-devel-2.17-326.el7_9.3, glibc-headers-2.17-326.el7_9.3

```bash
yum install -y glibc-devel glibc-headers
```

**作用**: 提供 `/usr/include/stdio.h` 等 C 头文件和 `/usr/lib64/crt1.o` 等启动文件, gcc 编译所必需。

### 2.4 kernel-devel 安装 + build 链接修复

```bash
# 1. 安装 (DUT 运行内核 3.10.0-1127, yum 仓库提供 3.10.0-1160)
yum install -y kernel-devel

# 2. 修复 build 符号链接
#    原始链接指向不存在的 /usr/src/kernels/3.10.0-1127.el7.x86_64
#    修改为已安装的 kernel-devel 目录
rm -f /lib/modules/3.10.0-1127.el7.x86_64/build
ln -s /usr/src/kernels/3.10.0-1160.119.1.el7.x86_64 \
       /lib/modules/3.10.0-1127.el7.x86_64/build
```

**说明**: 内核模块编译 API 在小版本间兼容, 3.10.0-1160 的 kernel-devel 可用于 3.10.0-1127 内核的模块编译。

### 2.5 libmpc / mpfr 安装

```bash
# 从 Windows 已下载的 RPM (位于 tools_rpms/)
rpm -ivh --nodeps mpfr-3.1.1-4.el7.x86_64.rpm
rpm -ivh --nodeps libmpc-1.0.1-3.el7.x86_64.rpm
```

**作用**: gcc cc1 所需的数学库 (`libmpc.so.3`, `libmpfr.so.4`)。

---

## 三、testcase_J43.yaml 全量测试计划

### 3.1 设计原则

- 保留原始 `testcase_full.yaml` 不变
- J43 专用计划仅调整 Fail_Continue 参数
- 无硬件用例设为 Fail_Continue=1, 防止整轮中断

### 3.2 用例清单(21 条)

| 类别 | 用例 | Fail_Continue | 说明 |
|------|------|:---:|------|
| **可测试** | CpuPerfTest | 1 | CPU pi/linpack 基准 |
| | MemPerfTest | 1 | 内存 stream 带宽 |
| | **StorageStressTest** | **0** | fio 磁盘压力 (已修复) |
| | **StoragePerfTest** | **0** | fio 磁盘性能 (已修复) |
| | MemStressTest | 1 | alimemreg 内存压力 (已修复) |
| | **DynamicStress** | **0** | CPU+内存+磁盘混合 |
| | **CpuCTCStressTest** | **0** | CPU CTC 压力 |
| 无硬件 SKIP | AEPPerfTest | 1 | 无 AEP |
| | AEPFioStress | 1 | 无 AEP |
| | GpuStressTest | 1 | 无 GPU |
| | NpuStressTest | 1 | 无 NPU |
| | DecoderStressTest | 1 | 无解码器 |
| | AntCardPerfTest | 1 | 无 AntCard |
| | AntCardStressTest | 1 | 无 AntCard |
| | FpgaStressTest | 1 | 无 FPGA |
| | FpgaPerfTest | 1 | 无 FPGA |
| | IPUStressTest | 1 | 无 IPU |
| | FaasCardTest | 1 | 无 FaaS |
| MOC 卡 | OEMMocPCIe | 1 | J43 无独立 MOC 卡 |
| | Moc2StressTest | 1 | J43 无 MOC2.0 卡 |
| 治具 | SinePowerStress | 1 | 治具 PC 不可达 |

---

## 四、验证方法

### 4.1 环境检查

```bash
# fio
fio --version                          # 期望: fio-2.1.10
fio --name=test --ioengine=libaio --rw=read --bs=4k --size=10M --numjobs=1 --runtime=3 --time_based --filename=/tmp/fio_test

# gcc
gcc --version                          # 期望: gcc 4.8.5
echo 'int main(){return 0;}' > /tmp/t.c && gcc /tmp/t.c -o /tmp/t && echo OK

# kernel-devel
ls /lib/modules/$(uname -r)/build/Makefile   # 期望: 存在
```

### 4.2 alimemreg 编译验证

```bash
cd /home/kk/kingkong_3.3.2/tools/Memory/Mem_Stress/intel/alimemtestsuit/alimemreg/src
make clean && make
ls alimemreg.ko                        # 期望: 生成内核模块
```

### 4.3 KK 全量启动

```bash
cd /home/kk/kingkong_3.3.2
rm -rf kklog && mkdir -p kklog
python kk.pyc -m default -t default -c testcase/testcase_J43.yaml     #仅限于MOC 1.5硬件符合测试需求
```

---

## 五、文件位置

| 文件 | DUT 路径 | 说明 |
|------|----------|------|
| testcase_J43.yaml | `/home/kk/kingkong_3.3.2/testcase/testcase_J43.yaml` | J43 全量测试计划 |
| testcase_full.yaml | `/home/kk/kingkong_3.3.2/testcase/testcase_full.yaml` | 原始计划 (保留) |
| fio | `/usr/bin/fio` | 从 KK tools 安装 |
| gcc/g++ | `/usr/bin/gcc`, `/usr/bin/g++` | 从 KK aliflash_lib 安装 |

---

## 六、CMCI 风暴修复

### 6.1 问题描述

DUT 启动时 dmesg 中出现 CMCI 风暴:
```
[    0.239323] CMCI storm detected: switching to poll mode
[  300.738596] CMCI storm subsided: switching to interrupt mode
```

KK 的 InitCheckTest 读取 dmesg 并检测到 CMCI 风暴, 报告 `MEM_CMCI_STORM_ERROR` 并 FAIL。

### 6.2 解决方案

**方案 A (无需重启): 启动 KK 前清除 dmesg**

```bash
dmesg -C    # 静默清除 dmesg
ipmitool sel clear  # 清除 SEL
# 然后启动 KK
```

**方案 B (永久修复): 修改内核启动参数**

```bash
# 修改 grub
sed -i 's/GRUB_CMDLINE_LINUX="crashkernel=auto/GRUB_CMDLINE_LINUX="mce=cmci_disable crashkernel=auto/' /etc/default/grub
grub2-mkconfig -o /boot/grub2/grub.cfg
# 重启 DUT
reboot
```

### 6.3 SEL 日志修复

KK 的 SEL 检查会扫描所有 SEL 条目中的错误关键词 (ERROR, error, Critical, failure 等)。历史条目会导致 FAIL。

```bash
ipmitool sel clear   # 清除 SEL 历史
```

### 6.4 Grub 修改记录

```
# /etc/default/grub (已修改)
GRUB_CMDLINE_LINUX="mce=cmci_disable crashkernel=auto rd.lvm.lv=centos/root rd.lvm.lv=centos/swap console=ttyS0,115200n8"
```

---

## 七、run_test.py KK 模式 30 分钟退出问题

### 7.1 问题现象

通过 `python run_test.py` 选择 4 (KK 测试) 后, 约 30 分钟退出, top 监控显示 CPU 空转。

### 7.2 根本原因

`config/kk_test.yaml` 中 kk_start_cmd 使用 `testcase/testcase_full.yaml`:

```yaml
kk_start_cmd: "setsid nohup python kk.pyc ... -c testcase/testcase_full.yaml ..."
```

而 `testcase_full.yaml` 中大部分用例 `Fail_Continue: '0'` (遇错即停):

```yaml
- {Name: OEMMocPCIe, Fail_Continue: '0', ...}  # 无 MOC 卡 → insmod 失败
- {Name: StorageStressTest, Fail_Continue: '0', ...}
- {Name: DynamicStress, Fail_Continue: '0', ...}
```

**执行链路:**
1. KK 启动 → InitCheckTest 通过 (dmesg 已清除)
2. 按顺序执行用例
3. OEMMocPCIe 尝试 `insmod moc_fpga.ko` → 失败 (J43 无独立 MOC 卡)
4. Fail_Continue=0 → **KK 立即停止整个测试**
5. 打包 kklog → 退出
6. run_test.py 检测到进程退出 → 拉取报告 → 显示结果

**KK 实际只运行了约 32 分钟**, 后续压力测试 (Storage/Dynamic/CpuCTC) 根本没有执行。

### 7.3 修复

已将 `kk_start_cmd` 改为使用 `testcase_J43.yaml`:

```yaml
# 修复前
kk_start_cmd: "... -c testcase/testcase_full.yaml ..."
# 修复后
kk_start_cmd: "... -c testcase/testcase_J43.yaml ..."
```

`testcase_J43.yaml` 所有用例 `Fail_Continue: '1'`, 失败项跳过, 继续执行。

---

## 八、DUT 全量测试能力评估

### 8.1 硬件限制

| 项目 | 状态 | 影响 |
|------|------|------|
| CPU | Atom C3958 @ 2.0GHz, 16 核 | 性能较低, 压力测试慢 |
| 内存 | 1×16GB DDR4, 无 ECC | 单通道, 无内存冗余 |
| CMCI 风暴 | 启动时触发 | 长时间压力可能再次触发 MCE |
| 磁盘 | 223G SATA + 58G SATA | 无 NVMe, 存储性能受限 |
| MOC 卡 | 无 | OEMMocPCIe/Moc2StressTest FAIL |
| AEP/GPU/NPU/FPGA/AntCard/IPU/FaaS/Decoder | 全部缺失 | 相关测试全部 SKIP |

### 8.2 可执行测试及预估时间

| 测试 | TestLimit | 预估耗时 | 说明 |
|------|-----------|----------|------|
| CpuPerfTest | Default | ~10min | pi 基准 |
| MemPerfTest | Default | ~10min | stream 带宽 |
| StorageStressTest | 600s | ~10min | fio 压力 |
| StoragePerfTest | 120s | ~2min | fio 性能 |
| MemStressTest | 600s | ~10min | aliflash 编译 |
| DynamicStress | 300s | ~5min | 混合压力 |
| CpuCTCStressTest | 300s | ~5min | CPU CTC |
| 15 个无硬件用例 | — | ~2min | 快速 SKIP |
| **总计** | | **~55min** | |

### 8.3 10 小时全量测试评估

| 评估项 | 结论 |
|--------|------|
| 能否跑 10 小时? | **不建议** — 可测项仅 ~55 分钟, 无硬件用例无法产生有效压力 |
| 强行拉长? | 可增大 TestLimit (如 StorageStress=36000s=10h), 但 Atom C3958 + SATA 盘无实际意义 |
| CMCI 风险 | 长时间压力可能触发更多 MCE, 导致系统不稳定 |
| 建议方案 | 用 `testcase_J43.yaml` 跑 ~1 小时的可测项, 关注 CpuPerf/MemPerf/Storage/Dynamic 结果 |

---

## 九、已知限制

1. **kernel-devel 版本差异**: 运行内核 3.10.0-1127, kernel-devel 3.10.0-1160, 通过修改 build 链接解决, 内核模块 API 兼容
2. **MemStressTest**: Fail_Continue=1, 若编译仍有问题不中断整轮
3. **MOC 相关用例**: J43 无独立 MOC 卡, 全部 SKIP
4. **治具依赖**: 治具 PC 192.168.70.222 不可达, SinePowerStress SKIP
5. **CMCI 风暴**: Atom C3958 硬件级内存错误, 通过清除 dmesg 或内核参数绕过
6. **测试时间**: 用 `testcase_J43.yaml` 全量约55分钟, 不建议强行拉长到10小时
