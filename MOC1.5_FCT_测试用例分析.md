# MOC 1.5 FCT 测试用例分析文档

> 生成时间: 2026-09-21  
> 测试套件: `config/test_plan_v1.5.yaml`  
> 用例目录: `MOC1_5_FCT/`

---

## 目录

- [1. 测试总览](#1-测试总览)
- [2. 各测试用例详细分析](#2-各测试用例详细分析)
  - [1 Power_cable_check](#1-power_cable_check)
  - [2 UPDATE_MAC_FOR_RJ45_AND_SFP_25G](#2-update_mac_for_rj45_and_sfp_25g)
  - [3 CHECK_POWER_OFF_MOC](#3-check_power_off_moc)
  - [4 RTC_CLOCK_SET_MOC](#4-rtc_clock_set_moc)
  - [5 VPD_CHECK_FOR_CPU_BOARD](#5-vpd_check_for_cpu_board)
  - [6 VPD_CHECK_FOR_FPGA_BOARD](#6-vpd_check_for_fpga_board)
  - [7 SET_MFG_DATE](#7-set_mfg_date)
  - [8 CHECK_MAC_OVER_IE_LAN](#8-check_mac_over_ie_lan)
  - [9 SCAN_PCI_DEVICE_SERVER_OS](#9-scan_pci_device_server_os)
  - [10 SCAN_PCI_DEVICE_MOC_OS](#10-scan_pci_device_moc_os)
  - [11 CHECK_RUN_RESULT_FOR_MOC_PCIE_TEST](#11-check_run_result_for_moc_pcie_test)
  - [12 CHECK_RUN_RESULT_FOR_SERVER_PCIE_TEST](#12-check_run_result_for_server_pcie_test)
  - [13 IPERF_SERVER / 24 IPERF_SERVER_ON_PC](#13-iperf_server--24-iperf_server_on_pc)
  - [14 IPERF_TEST_MOC_RJ451](#14-iperf_test_moc_rj451)
  - [15 IPERF_TEST_MOC](#15-iperf_test_moc)
  - [16 FPGA_IMAGE_CHECK_MOC](#16-fpga_image_check_moc)
  - [17 IE_SEND_TEMP_TO_CPLD](#17-ie_send_temp_to_cpld)
  - [18 DMESG_CHECK](#18-dmesg_check)
  - [19 SEL_INFO_CHECK_MOC](#19-sel_info_check_moc)
  - [20 LED_Blink_check](#20-led_blink_check)
  - [21 SDR_DUMP_MOC](#21-sdr_dump_moc)
  - [22~23 日志清理组](#2223-日志清理组)
- [3. 硬件故障速查表](#3-硬件故障速查表)

---

## 1. 测试总览

MOC 1.5 FCT 共 **24 个测试项**，覆盖 J43 MOC 设备的全部硬件检测需求：

| 测试组 | ID 范围 | 测试项数 | 测试目标 |
|--------|---------|---------|---------|
| 电源检查 | 1, 3 | 2 | 电源线连接、DUT 关机状态 |
| MAC 烧录 | 2, 8 | 2 | RJ45/SFP 25G NIC MAC 地址写入与校验 |
| RTC 时钟 | 4 | 1 | RTC 时钟设置与精度 |
| VPD/FRU | 5, 6, 7 | 3 | CPU 板 FRU、FPGA 板 FRU、制造日期 |
| PCIe 检查 | 9, 10, 11, 12 | 4 | Server 端/MOC 端 PCIe 设备扫描与压力测试 |
| 网络性能 | 13, 24, 14, 15 | 4 | iperf3 服务端/客户端、RJ45/SFP 带宽 |
| FPGA 检查 | 16 | 1 | FPGA 固件版本验证 |
| 温度检查 | 17 | 1 | CPU/FPGA/DIMM 温度传感器 |
| 日志检查 | 18, 19 | 2 | dmesg 内核日志、SEL 系统事件日志 |
| LED 检查 | 20 | 1 | MOC 卡 LED 状态 |
| SDR 检查 | 21 | 1 | 全部 SDR 传感器状态 |
| 日志清理 | 22, 23 | 2 | 清理 dmesg 和 SEL |

---

## 2. 各测试用例详细分析

### 1 Power_cable_check

| 属性 | 值 |
|------|-----|
| **文件** | `Power_cable_check.py` |
| **检测硬件** | 电源线连接 |
| **SSH 目标** | OS |
| **执行命令** | `ipmitool raw 6 0x52 1 0xc0 1 0x1c` |

**PASS 判定**: returncode == 0

**FAIL 判定**: returncode != 0

**硬件故障分析**: 电源线松动或断开、BMC 未响应、IPMI 通信异常

---

### 2 UPDATE_MAC_FOR_RJ45_AND_SFP_25G

| 属性 | 值 |
|------|-----|
| **文件** | `UPDATE_MAC_FOR_RJ45_AND_SFP_25G.py` |
| **检测硬件** | NIC（RJ45 + SFP 25G）MAC 地址 |
| **SSH 目标** | OS |
| **执行命令** | `test -x {eeupdate64e_path}`（检查工具存在）<br>`{eeupdate64e_path} /nic=1 /mac=00E0EC888B4E` |

**PASS 判定**: 工具存在 且 returncode == 0 且输出包含 "done"/"success"/"ok"（或 returncode=0 即可）

**SKIP 判定**: `eeupdate64e` 工具不存在或不可执行

**FAIL 判定**: returncode != 0 — MAC 更新失败

**硬件故障分析**: NIC 硬件故障、eeupdate64e 二进制文件缺失/损坏

---

### 3 CHECK_POWER_OFF_MOC

| 属性 | 值 |
|------|-----|
| **文件** | `CHECK_POWER_OFF_MOC.py` |
| **检测硬件** | DUT 关机状态 |
| **执行方式** | 本地 `subprocess.run(["ping", "-c", "3", "192.168.70.110"])`（非 SSH） |

**PASS 判定**: ping 失败（returncode != 0）— MOC 不可达，确认已关机

**FAIL 判定**: ping 成功（returncode == 0）— MOC 仍在线，关机未完成

**硬件故障分析**: DUT 未成功关机、OS 挂起、电源管理异常

---

### 4 RTC_CLOCK_SET_MOC

| 属性 | 值 |
|------|-----|
| **文件** | `RTC_CLOCK_SET_MOC.py` |
| **检测硬件** | RTC 实时时钟 |
| **SSH 目标** | OS |
| **执行命令** | `date -u -s '{time_str}' && hwclock -w && date`<br>`date +%s` |
| **阈值** | 时钟漂移 < 60 秒 |

**PASS 判定**: 所有命令成功 且 `|os_time - real_time| < 60` 秒

**FAIL 判定**: 命令失败 或 时钟漂移 ≥ 60 秒

**硬件故障分析**: RTC 电池耗尽、时钟芯片故障、NTP 干扰

---

### 5 VPD_CHECK_FOR_CPU_BOARD

| 属性 | 值 |
|------|-----|
| **文件** | `VPD_CHECK_FOR_CPU_BOARD.py` |
| **检测硬件** | CPU 板 FRU VPD 数据 |
| **SSH 目标** | OS |
| **执行命令** | `ipmitool fru print 0` |

**PASS 判定**: returncode == 0 且输出包含全部必填字段：
- Chassis Part Number
- Board Mfg
- Board Product
- Product Manufacturer
- Product Name

**FAIL 判定**: returncode != 0 或输出为空 或任一必填字段缺失

**硬件故障分析**: FRU 未烧录、EEPROM 写入失败、BMC 无法读取 FRU slot 0

---

### 6 VPD_CHECK_FOR_FPGA_BOARD

| 属性 | 值 |
|------|-----|
| **文件** | `VPD_CHECK_FOR_FPGA_BOARD.py` |
| **检测硬件** | FPGA 板 FRU VPD 数据 |
| **SSH 目标** | OS |
| **执行命令** | `ipmitool fru print 1` |

**PASS 判定**: returncode == 0 且输出包含全部必填字段（同 ID 5）

**FAIL 判定**: returncode != 0 或输出为空 或任一必填字段缺失

**硬件故障分析**: FPGA FRU 未烧录、EEPROM 故障、BMC 无法读取 FRU slot 1

---

### 7 SET_MFG_DATE

| 属性 | 值 |
|------|-----|
| **文件** | `SET_MFG_DATE.py` |
| **检测硬件** | 主板制造日期（FRU 字段） |
| **SSH 目标** | OS |
| **执行命令**（回退链） | 1. `ipmitool fru edit 0 field b 0 '{date_str}'`<br>2. 若失败: `ipmitool raw 0x0a 0x12 0x00 0x83 0x00 0x12 0x7d 0xb4` |

**PASS 判定**: 任一命令成功（returncode == 0）

**SKIP 判定**: raw 命令返回 "Command illegal" 或 "rsp=0xcd"（硬件不支持）

**FAIL 判定**: 两种方法均失败 — FRU 写入错误

**硬件故障分析**: FRU 写保护启用、EEPROM 硬件故障、BMC 命令不支持

---

### 8 CHECK_MAC_OVER_IE_LAN

| 属性 | 值 |
|------|-----|
| **文件** | `CHECK_MAC_OVER_IE_LAN.py` |
| **检测硬件** | IPMI LAN 通道 MAC 地址 |
| **SSH 目标** | OS |
| **执行命令** | `ipmitool lan print 1` |

**PASS 判定**: returncode == 0 且输出包含 "MAC Address" 且 MAC 不是 `00:00:00:00:00:00`

**FAIL 判定**: 命令失败 或 输出为空 或 "MAC Address" 缺失 或 MAC 全零

**硬件故障分析**: LAN 通道未配置、NIC 未链接、BMC 网络栈异常

---

### 9 SCAN_PCI_DEVICE_SERVER_OS

| 属性 | 值 |
|------|-----|
| **文件** | `SCAN_PCI_DEVICE_SERVER_OS.py` |
| **检测硬件** | Server 端 PCIe 设备（CPU 板侧） |
| **SSH 目标** | OS |
| **执行命令** | `lspci -vv` |

**PASS 判定**: returncode == 0 且输出包含 "Device ID" 或 "LnkCap" 行（至少 1 条）

**FAIL 判定**: 命令失败 或 输出为空 或 未找到 "Device ID"/"LnkCap" 行

**硬件故障分析**: PCIe 总线故障、无设备检测到、内核驱动问题

---

### 10 SCAN_PCI_DEVICE_MOC_OS

| 属性 | 值 |
|------|-----|
| **文件** | `SCAN_PCI_DEVICE_MOC_OS.py` |
| **检测硬件** | MOC 卡侧 PCIe 设备 |
| **SSH 目标** | OS |
| **执行命令** | `lspci -nn \| wc -l`（设备计数）<br>`lspci -vv`（详细扫描） |

**PASS 判定**: 两条命令均成功 且设备计数 ≥ 1

**FAIL 判定**: 任一命令失败 或设备计数 < 1

**硬件故障分析**: MOC 卡未插入、PCIe lane 故障、FPGA 未初始化

---

### 11 CHECK_RUN_RESULT_FOR_MOC_PCIE_TEST

| 属性 | 值 |
|------|-----|
| **文件** | `CHECK_RUN_RESULT_FOR_MOC_PCIE_TEST.py` |
| **检测硬件** | MOC 端 PCIe 压测环境（网络/FPGA 设备） |
| **SSH 目标** | OS |
| **执行命令** | `test -d {path}`（检查脚本目录）<br>`ls {script_dir}/test/`（检查测试文件）<br>`find {script_dir} -name '*.sh' -o -name 'Makefile'`<br>`lspci -vv \| grep -c 'Ethernet\|Network\|FPGA\|Xilinx'` |

**PASS 判定**: 脚本目录存在 且 网络/FPGA PCIe 设备计数 ≥ 1

**SKIP 判定**: 脚本目录不存在 或 测试目录为空 或 无网络/FPGA 设备

**FAIL 判定**: 无（仅返回 PASS 或 SKIP）

**硬件故障分析**: PCIe 测试脚本未部署、MOC FPGA 未在 PCIe 总线上枚举

---

### 12 CHECK_RUN_RESULT_FOR_SERVER_PCIE_TEST

| 属性 | 值 |
|------|-----|
| **文件** | `CHECK_RUN_RESULT_FOR_SERVER_PCIE_TEST.py` |
| **检测硬件** | Server 端 PCIe 链路能力 |
| **SSH 目标** | OS |
| **执行命令** | `lspci -vv \| grep -c 'LnkCap'` |
| **超时** | 600 秒（含 3 次重试） |

**PASS 判定**: 输出为数字 且 count > 0（至少 1 个设备有 LnkCap）

**FAIL 判定**: 输出非数字 或 count == 0 — 无 PCIe 设备具有链路能力

**硬件故障分析**: PCIe 插槽故障、设备未插入、BIOS 未枚举 PCIe

---

### 13 IPERF_SERVER / 24 IPERF_SERVER_ON_PC

| 属性 | 值 |
|------|-----|
| **文件** | `IPERF_SERVER.py` / `IPERF_SERVER_ON_PC.py` |
| **检测硬件** | iperf3 服务端进程 |
| **执行方式** | ID 13: SSH 到 OS<br>ID 24: 本地 subprocess（Windows） |

**ID 13 (DUT 端)**:
- 检查: `ps aux \| grep iperf3 \| grep -v grep`
- 启动: `nohup iperf3 -s > /dev/null 2>&1 &`
- 验证: 3 秒后再次检查进程

**ID 24 (PC 端)**:
- 检查: `tasklist /fi "imagename eq iperf3.exe"`
- 启动: `D:\iperf3.20\iperf3.exe -s -p 5201`
- 验证: 2 秒后再次检查

**PASS 判定**: iperf3 已运行 或 启动后确认运行

**FAIL 判定**: iperf3 未找到、启动失败、启动后未检测到

**硬件故障分析**: iperf3 二进制缺失、端口 5201 被占用、系统资源问题

---

### 14 IPERF_TEST_MOC_RJ451

| 属性 | 值 |
|------|-----|
| **文件** | `IPERF_TEST_MOC_RJ451.py` |
| **检测硬件** | RJ45 网络接口（DUT→PC 带宽） |
| **SSH 目标** | OS |
| **执行命令** | `iperf3 -c {server} -t 10 -i 2`（server 默认 `192.168.70.10`） |
| **阈值** | 带宽 ≥ 900 Mbit/s |

**PASS 判定**: returncode == 0 且解析带宽 ≥ 900 Mbit/s

**SKIP 判定**: "No route to host" 或 "Connection refused" — iperf3 服务端不可达

**FAIL 判定**: returncode != 0 或 带宽无法解析 或 带宽 < 900 Mbit/s

**硬件故障分析**: 网线问题、RJ45 PHY 故障、交换机/端口配置错误、服务端宕机

---

### 15 IPERF_TEST_MOC

| 属性 | 值 |
|------|-----|
| **文件** | `IPERF_TEST_MOC.py` |
| **检测硬件** | 网络接口（DUT→PC 带宽，SFP 25G） |
| **SSH 目标** | OS |
| **执行命令** | `iperf3 -c {server} -t 10 -i 2` |
| **阈值** | 带宽 ≥ 900 Mbit/s |
| **重试** | 3 次 |

**PASS 判定**: returncode == 0 且解析带宽 ≥ 900 Mbit/s

**SKIP 判定**: "No route to host" 或 "Connection refused"

**FAIL 判定**: returncode != 0 或 带宽 < 900 Mbit/s（重试后仍失败）

**硬件故障分析**: SFP 模块故障、链路协商问题、线缆/连接器问题

---

### 16 FPGA_IMAGE_CHECK_MOC

| 属性 | 值 |
|------|-----|
| **文件** | `FPGA_IMAGE_CHECK_MOC.py` |
| **检测硬件** | FPGA 固件版本 |
| **SSH 目标** | OS |
| **执行命令** | 4 条 IPMI raw 命令：|
| | 1. `ipmitool raw 0x06 0x52 0x01 0xc0 0x00 0x08 0x03` |
| | 2. `ipmitool raw 0x06 0x52 0x01 0xc0 0x00 0x0B 0x89` |
| | 3. `ipmitool raw 0x06 0x52 0x01 0xc0 0x00 0x0B 0xa9` |
| | 4. `ipmitool raw 0x06 0x52 0x01 0xc0 0x01 0x0A` |

**PASS 判定**: 全部 4 条命令 returncode == 0

**FAIL 判定**: 任一命令失败（report 前 2 条失败）

**硬件故障分析**: FPGA 未烧录、固件损坏、IPMI raw 命令不支持、FPGA 不在总线上

---

### 17 IE_SEND_TEMP_TO_CPLD

| 属性 | 值 |
|------|-----|
| **文件** | `IE_SEND_TEMP_TO_CPLD.py` |
| **检测硬件** | 温度传感器（CPU0、FPGA、DIMM0、DIMM1、MELX） |
| **SSH 目标** | OS |
| **执行命令** | `ipmitool sdr type Temperature` |
| **阈值** | 默认 10-90°C（各传感器独立配置） |

**PASS 判定**: 所有必填传感器存在 且 每个在配置范围内：
- CPU0 Temp
- FPGA Temp
- CPU0 DIMM0 Temp
- CPU0 DIMM1 Temp

**FAIL 判定**: 命令失败 或 无温度数据解析到 或 任一必填传感器缺失 或 任一传感器超范围

**硬件故障分析**: 热传感器故障、过热、风扇故障、散热器未安装、CPLD 通信错误

---

### 18 DMESG_CHECK

| 属性 | 值 |
|------|-----|
| **文件** | `DMESG_CHECK.py` |
| **检测硬件** | 内核日志（dmesg）— 错误模式检查 |
| **SSH 目标** | OS |
| **执行命令** | `dmesg` |
| **黑名单** | `DMESG_BLACKLIST_DEFAULT`（36 个模式） |

**关键黑名单模式**（部分）:
- GPU: `NVRM: RmInitAdapter failed`, `XID 48/81/54/63/64/79`, `GPU has fallen off the bus`
- 电源: `power predictive failure`, `Power fault`
- 温度: `Temperature above threshold`
- 存储: `Media error`, `I/O error`, `scsi hang`, `Blocked for more than`
- 内存: `correctable error`, `Machine check events`
- 网络: `transmit timed out`

**白名单**: 可通过 `sel_whitelist` 环境变量配置

**PASS 判定**: returncode == 0 且 无黑名单命中（白名单过滤后）

**FAIL 判定**: 命令失败 或 输出为空 或 任何黑名单模式匹配

**硬件故障分析**: GPU 错误（XID）、电源问题、磁盘 I/O 错误、温度阈值超限、网卡链路不稳定、内存错误

---

### 19 SEL_INFO_CHECK_MOC

| 属性 | 值 |
|------|-----|
| **文件** | `SEL_INFO_CHECK_MOC.py` |
| **检测硬件** | IPMI 系统事件日志（SEL） |
| **SSH 目标** | OS |
| **执行命令** | `ipmitool sel list` |
| **黑名单** | `error`, `critical`, `panic`, `fatal`（硬编码） |
| **白名单**: 可配置 |

**PASS 判定**: returncode == 0 且 （SEL 为空/"no entries"）或 无黑名单命中

**FAIL 判定**: 命令失败 或 任何黑名单模式在 SEL 条目中找到

**硬件故障分析**: BMC 记录了硬件错误、温度跳闸、ECC 错误、电源故障、处理器问题

---

### 20 LED_Blink_check

| 属性 | 值 |
|------|-----|
| **文件** | `LED_Blink_check.py` |
| **检测硬件** | MOC 卡 LED 状态 |
| **SSH 目标** | OS |
| **执行命令** | `ipmitool raw 6 0x52 1 0xc0 1 0x09` |

**PASS 判定**: returncode == 0 且 输出为 `"00"` 或 `"04"`（LED 正常/J43 适配正常）

**FAIL 判定**: 命令失败 或 输出为 `"00"`/`"04"` 以外的任何值

**硬件故障分析**: LED 控制器故障、FPGA GPIO 问题、LED 电路硬件故障

---

### 21 SDR_DUMP_MOC

| 属性 | 值 |
|------|-----|
| **文件** | `SDR_DUMP_MOC.py` |
| **检测硬件** | 全部 SDR（传感器数据记录） |
| **SSH 目标** | OS |
| **执行命令** | `ipmitool sdr list` |

**状态解读**:
- `ok` = 正常
- `ns` = 不存在（跳过）
- 其他（`cr`/`nr`/`lnr`/`lcr`/`ucr`/`unr`）= 异常

**PASS 判定**: returncode == 0 且 输出非空 且 无异常状态传感器

**FAIL 判定**: 命令失败 或 输出为空 或 任何传感器处于异常状态

**硬件故障分析**: 传感器硬件故障、BMC 传感器校准错误、环境阈值超限

---

### 22~23 日志清理组

| ID | 模块名 | 检测目标 | 执行命令 | PASS 条件 | FAIL 条件 |
|----|--------|---------|---------|----------|----------|
| 22 | LINUX_EXEC_DMESG_CLEAR | 内核日志缓冲区 | `dmesg -C` | returncode=0 | returncode!=0 |
| 23 | LINUX_EXEC_SEL_CLEAR | SEL 事件日志 | `ipmitool sel clear` | returncode=0 | returncode!=0 |

**硬件故障分析**: 权限不足、SELinux/AppArmor 阻止、BMC 固件问题、SEL 写保护、IPMI 通信失败

---

## 3. 硬件故障速查表

| 故障类型 | 可能关联的测试项 | 典型 FAIL 表现 |
|---------|----------------|---------------|
| **电源线问题** | 1, 3 | ipmitool 命令失败、ping DUT 仍可达 |
| **NIC MAC 故障** | 2, 8 | eeupdate64e 失败、IPMI LAN MAC 全零 |
| **RTC 时钟异常** | 4 | 时钟设置失败、漂移 ≥ 60 秒 |
| **FRU 未烧录** | 5, 6, 7 | fru print 字段缺失、制造日期写入失败 |
| **PCIe 设备故障** | 9, 10, 11, 12 | lspci 无设备、LnkCap 缺失、设备计数不足 |
| **iperf3 服务异常** | 13, 24 | 服务端未启动、进程未检测到 |
| **网络带宽不足** | 14, 15 | iperf3 带宽 < 900 Mbit/s、连接不可达 |
| **FPGA 固件问题** | 16 | IPMI raw 命令失败、FPGA 未在总线上 |
| **温度传感器异常** | 17 | 传感器缺失、温度超范围（10-90°C） |
| **内核日志错误** | 18 | dmesg 匹配黑名单（GPU/电源/存储/内存错误） |
| **SEL 事件异常** | 19 | SEL 包含 error/critical/panic/fatal |
| **LED 状态异常** | 20 | LED 返回值非 00/04 |
| **SDR 传感器异常** | 21 | 传感器状态为 cr/nr/lnr/lcr/ucr/unr |

---

## 4. MOC 1.5 与 MOC 2.0 测试项对比

| 测试类别 | MOC 1.5 特有 | MOC 2.0 特有 | 两者共有 |
|---------|-------------|-------------|---------|
| **电源** | 1-Power_cable, 3-CHECK_POWER_OFF | - | - |
| **MAC** | 2-UPDATE_MAC(SFP), 8-CHECK_MAC_IE_LAN | 4-2-Update_CPU_MAC, 4-3-CHECK_MAC_CPU | - |
| **RTC** | 4-RTC_CLOCK_SET | 12-1-SET, 12-2-CHECK, 15-4-CHECK | 类似逻辑 |
| **FRU** | 5-VPD_CPU, 6-VPD_FPGA, 7-SET_MFG_DATE | 14-1-UPDATE_MFG, 14-3-FRU_CHECK | 类似逻辑 |
| **PCIe** | 9/10-SCAN, 11/12-CHECK_RESULT | 16-1-SCAN_Mega | 命令相同 |
| **网络** | 13/24-IPERF_SERVER, 14-RJ451, 15-SFP | 17-2-IPERF_Mega | iperf3 相同 |
| **FPGA** | 16-FPGA_IMAGE_CHECK | 15-8-FPGA_Chip_ID | 都检查 FPGA |
| **温度** | 17-IE_SEND_TEMP | 15-7-SENSOR_TEMP | 类似逻辑 |
| **日志** | 18-DMESG, 19-SEL | 19-1~19-8 全面检查组 | 黑名单机制 |
| **LED** | 20-LED_Blink | 11-1/11-2-LED_ON/OFF | LED 控制 |
| **SDR** | 21-SDR_DUMP | 19-8-SDR_DUMP | 相同逻辑 |
| **SSD** | - | 7-1/21-1-POH, 9-1-FW_UPDATE, 13-5-FW_CHECK | MOC2.0 独有 |
| **USB** | - | 10-1-CHECK, 18-1-TEST | MOC2.0 独有 |
| **BMC 检查** | - | 13-1/13-2/13-3/15-2/15-3 | MOC2.0 独有 |
| **CPU/MEM** | - | 15-5-CPU, 15-6-MEMORY | MOC2.0 独有 |
| **Eeprom** | - | 15-9-READ_WRITE_EEPROM | MOC2.0 独有 |
