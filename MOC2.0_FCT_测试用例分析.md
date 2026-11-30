# MOC 2.0 FCT 测试用例分析文档

> 生成时间: 2026-09-21  
> 测试套件: `config/test_plan_v2.0.yaml`  
> 用例目录: `MOC2_0_FCT/`

---

## 目录

- [1. 测试总览](#1-测试总览)
- [2. 各测试用例详细分析](#2-各测试用例详细分析)
  - [4-1 I2C_Scan_Test](#4-1-i2c_scan_test)
  - [4-2 Update_CPU_MAC](#4-2-update_cpu_mac)
  - [4-3 CHECK_MAC_FOR_CPU](#4-3-check_mac_for_cpu)
  - [5-3 Console_cpu](#5-3-console_cpu)
  - [7-1 CHECK_SSD_Power_On_Hours_750](#7-1-check_ssd_power_on_hours_750)
  - [9-1 SSD_FW_UPDATE](#9-1-ssd_fw_update)
  - [10-1 USB3_0_CHECK](#10-1-usb3_0_check)
  - [11-1 LED_POWER_ON / 11-2 LED_POWER_OFF](#11-1-led_power_on--11-2-led_power_off)
  - [12-1 RTC_CLOCK_SET_Mega / 12-2 RTC_CLOCK_CHECK](#12-1-rtc_clock_set_mega--12-2-rtc_clock_check)
  - [13-1 FW_VERSION_CHECK](#13-1-fw_version_check)
  - [13-2 CHECK_USER_LIST](#13-2-check_user_list)
  - [13-3 CHECK_IPMI_INFO](#13-3-check_ipmi_info)
  - [13-5 SSD_FW_CHECK](#13-5-ssd_fw_check)
  - [14-1 UPDATE_BOARD_MFG_DATE](#14-1-update_board_mfg_date)
  - [14-3 FRU_CHECK](#14-3-fru_check)
  - [15-2 BMC_CPU_CHECK](#15-2-bmc_cpu_check)
  - [15-3 BMC_MEM_CHECK](#15-3-bmc_mem_check)
  - [15-4 RTC_CHECK_Mega](#15-4-rtc_check_mega)
  - [15-5 CPU_CHECK](#15-5-cpu_check)
  - [15-6 MEMORY_CHECK](#15-6-memory_check)
  - [15-7 SENSOR_TEMP_CHECK](#15-7-sensor_temp_check)
  - [15-8 FPGA_Chip_ID_Check](#15-8-fpga_chip_id_check)
  - [15-9 READ_WRITE_EEPROM_Mega](#15-9-read_write_eeprom_mega)
  - [16-1 SCAN_PCI_DEVICE_Mega_OS](#16-1-scan_pci_device_mega_os)
  - [17-2 IPERF_TEST_Mega_switch_port](#17-2-iperf_test_mega_switch_port)
  - [18-1 USB3_0_TEST](#18-1-usb3_0_test)
  - [19-1~19-8 日志/状态检查组](#19-119-8-日志状态检查组)
  - [20-1~20-2 日志清理组](#20-120-2-日志清理组)
  - [21-1 CHECK_SSD_Power_On_Hours](#21-1-check_ssd_power_on_hours)
- [3. 硬件故障速查表](#3-硬件故障速查表)

---

## 1. 测试总览

MOC 2.0 FCT 共 **37 个启用测试项**，分为以下测试组：

| 测试组 | ID 范围 | 测试项数 | 测试目标 |
|--------|---------|---------|---------|
| FLASH_CPU_MAC | 4-1 ~ 4-3 | 3 | I2C 总线、NIC MAC 地址烧录与验证 |
| PRE_SETUP_FCT | 5-3 | 1 | CPU 串口控制台连通性 |
| CHECK_SSD_POH_750 | 7-1 | 1 | SSD 通电时间 ≤750h |
| SSD_FW_UPDATE | 9-1 | 1 | SSD 固件升级 |
| USB_CHECK | 10-1 | 1 | USB3.0 接口识别 |
| CHECK_LED | 11-1 ~ 11-2 | 2 | 电源 LED 灯开关控制 |
| RTC_SET | 12-1 ~ 12-2 | 2 | RTC 时钟设置与精度校验 |
| FW_CHECK | 13-1 ~ 13-5 | 4 | BMC/BIOS/CPLD/FPGA 固件版本、用户列表、IPMI 信息、SSD FW |
| FRU_PROG_AND_CHECK | 14-1 ~ 14-3 | 2 | FRU 制造日期写入与字段校验 |
| CONFIG_CHECK | 15-2 ~ 15-9 | 8 | BMC CPU/MEM、RTC、CPU/MEM 规格、温度传感器、FPGA ID、EEPROM |
| PCI_TEST | 16-1 | 1 | PCIe 设备扫描（Mega 卡） |
| Iperf | 17-2 | 1 | 网络带宽压测 |
| USB_TEST | 18-1 | 1 | USB3.0 性能测试（fio） |
| STATUS_CHECK | 19-1 ~ 19-8 | 8 | BMC/OS dmesg、messages、SEL、SDR 全面检查 |
| LOG_CLEAR | 20-1 ~ 20-2 | 2 | 清理 dmesg 和 SEL |
| CHECK_SSD_POH_800 | 21-1 | 1 | SSD 通电时间 ≤800h（最终检查） |

---

## 2. 各测试用例详细分析

### 4-1 I2C_Scan_Test

| 属性 | 值 |
|------|-----|
| **文件** | `I2C_Scan_Test.py` |
| **检测硬件** | BMC I2C 总线设备 |
| **SSH 目标** | BMC |
| **执行命令** | `/usr/sbin/i2cdetect -y -a -q 1` |

**PASS 判定**: 输出包含十六进制地址（I2C 总线 1 上检测到设备）

**FAIL 判定**:
- returncode != 0
- 输出为空
- 输出中无十六进制数字

**硬件故障分析**: I2C 总线硬件故障、设备未连接、BMC 固件 I2C 驱动异常

---

### 4-2 Update_CPU_MAC

| 属性 | 值 |
|------|-----|
| **文件** | `Update_CPU_MAC.py` |
| **检测硬件** | NIC NVM MAC 地址 |
| **SSH 目标** | OS |
| **执行命令** | `/usr/bin/eeupdate64e /nic={2\|3} /mac_dump`（读取）<br>`/usr/bin/eeupdate64e /nic={2\|3} /erase`（擦除）<br>`/usr/bin/eeupdate64e /nic={2\|3} /mac=<预期MAC>`（写入） |
| **预期 MAC** | nic=2 → `00E0EC888B4E`，nic=3 → `00E0EC888B4F` |

**PASS 判定**: 两个 NIC 的 NVM MAC 均与预期值匹配（写入前已正确或擦除重写后正确）

**FAIL 判定**:
- 写入操作失败
- 写入后验证仍不匹配
- 擦除/写入过程异常

**硬件故障分析**: NIC 硬件故障、NVM 数据损坏、BIOS 刷写导致 MAC 丢失

---

### 4-3 CHECK_MAC_FOR_CPU

| 属性 | 值 |
|------|-----|
| **文件** | `CHECK_MAC_FOR_CPU.py` |
| **检测硬件** | CPU NIC MAC 地址（OS 层验证） |
| **SSH 目标** | OS |
| **执行命令** | `ifconfig -a` |

**PASS 判定**: ifconfig 输出同时包含 `00E0EC888B4E` 和 `00E0EC888B4F`

**FAIL 判定**: 任一 MAC 地址不在 ifconfig 输出中

**硬件故障分析**: NIC 驱动未加载、MAC 未被 4-2 正确写入、网卡接口未启动

---

### 5-3 Console_cpu

| 属性 | 值 |
|------|-----|
| **文件** | `Console_cpu.py` |
| **检测硬件** | CPU 串口控制台（ttyUSB1） |
| **SSH 目标** | OS |
| **执行命令** | `cu -l ttyUSB1 -s 115200`（打开串口）<br>`cat /etc/centos-release`（在串口会话中发送） |

**PASS 判定**: 串口会话建立成功，且 `cat /etc/centos-release` 回显包含 `centos (linux) release`

**FAIL 判定**:
- 串口无输出（超时/错误）
- 会话无法发送命令
- 回显不匹配 centos release 模式

**硬件故障分析**: 串口线未连接、串口线故障、波特率错误、OS 未启动

---

### 7-1 CHECK_SSD_Power_On_Hours_750

| 属性 | 值 |
|------|-----|
| **文件** | `CHECK_SSD_Power_On_Hours_750.py` |
| **检测硬件** | SSD 通电时间（SMART 属性 9） |
| **SSH 目标** | OS |
| **执行命令** | `lsscsi \| grep ATA`（枚举设备）<br>`smartctl -a /dev/sdX`（读取 SMART） |
| **阈值** | Power_On_Hours ≤ 750（可通过 `os_ssd_poh_max_750` 配置） |

**PASS 判定**: 所有 ATA 设备的 Power_On_Hours ≤ 750

**FAIL 判定**:
- 未找到 ATA 设备
- smartctl 执行失败
- 无法解析 Power_On_Hours
- 任一设备 Power_On_Hours > 750

**硬件故障分析**: SSD 使用时间过长、smartctl 未安装、SSD 硬件故障

---

### 9-1 SSD_FW_UPDATE

| 属性 | 值 |
|------|-----|
| **文件** | `SSD_FW_UPDATE.py` |
| **检测硬件** | SSD 固件版本 + SMART attr 187（Reported_Uncorrect） |
| **SSH 目标** | OS |
| **执行命令** | `smartctl -a /dev/sda`（读取 FW + attr 187）<br>`rpm -qa \| grep issdcm`（检查工具）<br>`issdcm -drive_index 0 -firmware_update <bin>`（刷写 FW） |

**升级路径**:

| 当前 FW | attr 187 | 操作 | 目标 FW |
|---------|----------|------|---------|
| N 前缀（Intel） | - | 升级 | N2010112 |
| XC311120 | 0 | 降级→升级 | XC31111A→XC311102 |
| XC311120 | !=0 | **直接 FAIL** | - |
| XC31111A | - | 升级 | XC311102 |
| XC311102 | 0 | 跳过（已完成） | XC311102 |
| XC311102 | !=0 | 返工 | XC311120→XC31111A→XC311102 |

**PASS 判定**: 最终 FW = `N2010112` 或 `XC311102` 且 attr 187 = 0

**FAIL 判定**:
- 刷写命令失败
- 刷写后 FW 版本不匹配
- 不识别的 FW 版本
- XC311120 且 attr 187 != 0（不可返工）

**硬件故障分析**: SSD 固件损坏、SSD 型号不匹配、刷写工具问题

---

### 10-1 USB3_0_CHECK

| 属性 | 值 |
|------|-----|
| **文件** | `USB3_0_CHECK.py` |
| **检测硬件** | USB3.0 接口（SanDisk U 盘） |
| **SSH 目标** | OS |
| **执行命令** | `lsusb \| grep SanDisk`（查找设备）<br>`lsusb -v -s <bus>:<dev> \| grep -i bcdUSB`（检查 USB 版本） |

**PASS 判定**: 找到 SanDisk 设备 且 `bcdUSB == 3.00`

**FAIL 判定**:
- 未找到 SanDisk 设备
- 命令执行失败
- bcdUSB != 3.00（插错端口或非 USB3.0 模式）

**硬件故障分析**: USB 测试工装未插入、USB 端口错误、USB3.0 控制器故障

---

### 11-1 LED_POWER_ON / 11-2 LED_POWER_OFF

| 属性 | 值 |
|------|-----|
| **文件** | `LED_POWER_ON.py` / `LED_POWER_OFF.py` |
| **检测硬件** | 电源指示 LED 灯（红色） |
| **SSH 目标** | OS |
| **执行命令** | `ipmitool raw 0x3e 0x01 0x00 0x4c 0xa5 0x01 0x01 0x00 0x01 0 0 0 0 0 0 0`（开）<br>`ipmitool raw 0x3e 0x01 0x00 0x4c 0xa5 0x01 0x01 0x01 0x01 0 0 0 0 0 0 0`（关） |

**PASS 判定**: returncode = 0 且 stderr 为空

**FAIL 判定**: returncode != 0 或 stderr 包含错误信息

**硬件故障分析**: IPMI 通信失败、BMC 固件问题、LED 硬件故障

---

### 12-1 RTC_CLOCK_SET_Mega / 12-2 RTC_CLOCK_CHECK

| 属性 | 值 |
|------|-----|
| **文件** | `RTC_CLOCK_SET_Mega.py` / `RTC_CLOCK_CHECK.py` |
| **检测硬件** | RTC 实时时钟 |
| **SSH 目标** | OS |

**RTC_CLOCK_SET 执行命令**:
1. `date -u -s "$(date -u '+%Y-%m-%d %H:%M:%S')"`（设置系统时间）
2. `hwclock -w`（写入 RTC 硬件）
3. `date`（确认）

**RTC_CLOCK_CHECK 执行命令**:
1. `date +%s`（hwclock 前 OS 时间）
2. `hwclock -r`（读取 RTC）
3. `date +%s`（hwclock 后 OS 时间）
4. 计算 `|RTC epoch - 平均(OS_before, OS_after)|`

**PASS 判定**:
- SET: 所有 3 条命令 returncode = 0 且无 stderr
- CHECK: 时间差 < 5 秒

**FAIL 判定**:
- SET: 任一命令失败
- CHECK: 时间差 ≥ 5 秒、hwclock -r 失败、时间解析失败

**硬件故障分析**: RTC 电池耗尽、BIOS 时钟写入失败、RTC 芯片漂移

---

### 13-1 FW_VERSION_CHECK

| 属性 | 值 |
|------|-----|
| **文件** | `FW_VERSION_CHECK.py` |
| **检测硬件** | BMC/BIOS/PCB/CPLD/FPGA 固件版本 |
| **SSH 目标** | BMC |
| **执行命令** | `ipmitool alioem version` |

**PASS 判定**: 输出包含全部 5 个组件（BMC1、BIOS1、PCB1、CPLD1、FPGA1），且 Version 字段非空

**FAIL 判定**:
- 命令执行失败
- 任一版本字段缺失或为空

**硬件故障分析**: 固件未烧录、组件缺失、BMC 固件不完整

---

### 13-2 CHECK_USER_LIST

| 属性 | 值 |
|------|-----|
| **文件** | `CHECK_USER_LIST.py` |
| **检测硬件** | IPMI 用户列表 |
| **SSH 目标** | OS |
| **执行命令** | `ipmitool user list 1` |

**PASS 判定**: 用户列表中存在用户 `taobao`

**FAIL 判定**:
- 命令执行失败
- 输出为空
- 用户 `taobao` 未找到

**硬件故障分析**: BMC 用户未配置、IPMI 初始化问题

---

### 13-3 CHECK_IPMI_INFO

| 属性 | 值 |
|------|-----|
| **文件** | `CHECK_IPMI_INFO.py` |
| **检测硬件** | BMC IPMI 设备信息 |
| **SSH 目标** | OS |
| **执行命令** | `ipmitool mc info` |

**PASS 判定**: 输出包含 Device Revision、Firmware Revision、IPMI Version，且均非空

**FAIL 判定**:
- 命令执行失败
- 任一字段缺失或为空

**硬件故障分析**: BMC 未响应、IPMI 协议栈异常、固件不完整

---

### 13-5 SSD_FW_CHECK

| 属性 | 值 |
|------|-----|
| **文件** | `SSD_FW_CHECK.py` |
| **检测硬件** | SSD 型号 + 固件版本 |
| **SSH 目标** | OS |
| **执行命令** | `lsscsi \| grep ATA`<br>`smartctl -a /dev/sdX` |

**PASS 判定**: 至少一块设备匹配预期组合：
- `INTEL SSDSCKJB240G7` + `N2010112`
- `INTEL SSDSCKKB240G8` + `XC311102`

**FAIL 判定**:
- 未找到 ATA 设备
- smartctl 失败
- 无设备匹配预期组合

**硬件故障分析**: SSD 型号不匹配、固件未升级（9-1 未执行）、SSD 未检测到

---

### 14-1 UPDATE_BOARD_MFG_DATE

| 属性 | 值 |
|------|-----|
| **文件** | `UPDATE_BOARD_MFG_DATE.py` |
| **检测硬件** | FRU Board Mfg Date（CPU FRU 0 + FPGA FRU 1） |
| **SSH 目标** | OS |
| **执行命令** | `date -u +%s`（获取当前 epoch）<br>`ipmitool raw 0x0a 0x12 0x00 0x3B 0x00 <min0> <min1> <min2>`（CPU FRU）<br>`ipmitool raw 0x0a 0x12 0x01 0x3B 0x00 <min0> <min1> <min2>`（FPGA FRU） |

**PASS 判定**: 两条 raw 命令 returncode = 0 且无 stderr

**FAIL 判定**: 任一命令失败

**硬件故障分析**: FRU 写入失败、BMC IPMI 问题、EEPROM 硬件故障

---

### 14-3 FRU_CHECK

| 属性 | 值 |
|------|-----|
| **文件** | `FRU_CHECK.py` |
| **检测硬件** | FRU 信息（CPU Board FRU 0 + FPGA Board FRU 1） |
| **SSH 目标** | OS |
| **执行命令** | `ipmitool fru print 0`<br>`ipmitool fru print 1` |

**PASS 判定**: 两个 FRU 均包含全部必填字段且非空：
- Chassis Part Number
- Board Mfg Date
- Board Mfg
- Board Product
- Product Manufacturer
- Product Name
- Product Version

**FAIL 判定**:
- 命令执行失败
- 任一 FRU 缺少必填字段或字段为空

**硬件故障分析**: FRU 未烧录、EEPROM 数据损坏、板卡未贴装

---

### 15-2 BMC_CPU_CHECK

| 属性 | 值 |
|------|-----|
| **文件** | `BMC_CPU_CHECK.py` |
| **检测硬件** | BMC CPU（ARM SoC） |
| **SSH 目标** | BMC |
| **执行命令** | `cat /proc/cpuinfo` |

**PASS 判定**: model name、BogoMIPS（>0）、Hardware 字段均存在且非空

**FAIL 判定**:
- 命令执行失败
- 任一字段缺失或为空

**硬件故障分析**: BMC OS 未启动、CPU 硬件故障、内核 panic

---

### 15-3 BMC_MEM_CHECK

| 属性 | 值 |
|------|-----|
| **文件** | `BMC_MEM_CHECK.py` |
| **检测硬件** | BMC 内存（RAM） |
| **SSH 目标** | BMC |
| **执行命令** | `cat /proc/meminfo` |

**PASS 判定**: MemTotal 字段存在且值 > 0

**FAIL 判定**:
- 命令执行失败
- MemTotal 缺失或 = 0

**硬件故障分析**: BMC RAM 故障、内存未检测到、内核问题

---

### 15-4 RTC_CHECK_Mega

| 属性 | 值 |
|------|-----|
| **文件** | `RTC_CHECK_Mega.py` |
| **检测硬件** | RTC 时钟精度（与真实时间对比） |
| **SSH 目标** | OS |
| **执行命令** | `date` + `date +%s` |

**PASS 判定**: `|OS epoch - time.time()| < 60s`（可通过 `os_time_diff_max` 配置）

**FAIL 判定**: 时间差 ≥ 60 秒、date 命令失败

**硬件故障分析**: RTC 未设置、时间未同步、RTC 电池耗尽

---

### 15-5 CPU_CHECK

| 属性 | 值 |
|------|-----|
| **文件** | `CPU_CHECK.py` |
| **检测硬件** | CPU 处理器信息（OS 层） |
| **SSH 目标** | OS |
| **执行命令** | `dmidecode -t processor` |

**PASS 判定**: Version、Current Speed、Core Count（≥1）、Thread Count（≥1）均存在

**FAIL 判定**:
- 命令执行失败
- 任一字段缺失/为空/无效

**硬件故障分析**: CPU 未被 BIOS 识别、dmidecode 不可用、硬件故障

---

### 15-6 MEMORY_CHECK

| 属性 | 值 |
|------|-----|
| **文件** | `MEMORY_CHECK.py` |
| **检测硬件** | 系统内存（RAM 模组） |
| **SSH 目标** | OS |
| **执行命令** | `dmidecode -t memory` |

**PASS 判定**:
- 至少 2 个已安装内存模组（Size > 0）
- 所有模组 Manufacturer 和 Part Number 一致且非空
- Maximum Capacity 字段存在

**FAIL 判定**:
- < 2 个模组
- 任一模组 Manufacturer/Part Number 为空/不一致
- Maximum Capacity 缺失

**硬件故障分析**: 内存未安装、混用不同规格内存、DIMM 插槽故障

---

### 15-7 SENSOR_TEMP_CHECK

| 属性 | 值 |
|------|-----|
| **文件** | `SENSOR_TEMP_CHECK.py` |
| **检测硬件** | 温度传感器（CPU、进风口、出风口、内存） |
| **SSH 目标** | OS |
| **执行命令** | `ipmitool alioem getsensorvalue`<br>`ipmitool sdr \| grep Temp` |

**PASS 判定**: 所有传感器在范围内：

| 传感器 | 范围 |
|--------|------|
| CPU Temperature | 10-83°C |
| CPU margin | 10-83°C |
| Inlet | <60°C |
| Outlet | <65°C |
| Memory | 10-75°C |
| SDR temp sensors | 各自规格范围内 |

**FAIL 判定**:
- 任一命令失败
- 传感器段缺失
- 任一值超出范围

**硬件故障分析**: 散热故障、风扇未工作、环境温度过高、传感器故障

---

### 15-8 FPGA_Chip_ID_Check

| 属性 | 值 |
|------|-----|
| **文件** | `FPGA_Chip_ID_Check.py` |
| **检测硬件** | Mega 卡 FPGA Chip ID |
| **SSH 目标** | OS |
| **执行命令** | `cd /home/kk/.../test_script && ./moc_i2c_st.sh r 0 244`（Chip ID bits 63:32）<br>`cd /home/kk/.../test_script && ./moc_i2c_st.sh r 0 240`（Chip ID bits 31:0） |

**PASS 判定**: 两条命令均 returncode=0 且输出包含有效 `val=` 十六进制数据

**FAIL 判定**:
- 任一命令失败
- 无有效数据返回

**硬件故障分析**: FPGA 未烧录、I2C 总线故障、脚本路径错误、FPGA 硬件故障

---

### 15-9 READ_WRITE_EEPROM_Mega

| 属性 | 值 |
|------|-----|
| **文件** | `READ_WRITE_EEPROM_Mega.py` |
| **检测硬件** | Mega 卡 FRU EEPROM |
| **SSH 目标** | OS |
| **执行命令** | `ipmitool raw 6 0x52 0x9 0xa6 2 0 0` |

**PASS 判定**: returncode = 0 且 stdout 非空（有返回数据）

**FAIL 判定**:
- returncode != 0
- 无输出

**硬件故障分析**: EEPROM 不可访问、I2C/SMBus 问题、硬件未连接

---

### 16-1 SCAN_PCI_DEVICE_Mega_OS

| 属性 | 值 |
|------|-----|
| **文件** | `SCAN_PCI_DEVICE_Mega_OS.py` |
| **检测硬件** | Mega 卡 PCIe 设备 |
| **SSH 目标** | OS |
| **执行命令** | `lspci -vv` |

**PASS 判定**: 解析到 ≥ 2 个 LnkSta = `Speed 8GT/s, Width x8` 的设备

**FAIL 判定**:
- 命令执行失败
- 无 PCI 设备解析到
- 少于 2 个 x8 设备

**硬件故障分析**: PCIe 插槽故障、FPGA 未检测到、PCIe 链路协商问题

---

### 17-2 IPERF_TEST_Mega_switch_port

| 属性 | 值 |
|------|-----|
| **文件** | `IPERF_TEST_Mega_switch_port.py` |
| **检测硬件** | 网络交换端口带宽 |
| **SSH 目标** | OS（iperf3 客户端）+ 本地 PC（iperf3 服务端） |
| **执行命令** | 本地: `iperf3.exe -s`（启动服务端）<br>OS: `iperf3 -c <server_ip> -t 10 -i 2` |
| **阈值** | 带宽 ≥ 900 Mbit/s（可通过 `iperf_min_mbps` 配置） |

**PASS 判定**: 带宽 ≥ 900 Mbit/s

**FAIL 判定**:
- DUT 上 iperf3 未安装
- 连接失败
- 带宽 < 900 Mbit/s

**硬件故障分析**: 网线问题、交换端口故障、NIC 驱动问题、带宽下降

---

### 18-1 USB3_0_TEST

| 属性 | 值 |
|------|-----|
| **文件** | `USB3_0_TEST.py` |
| **检测硬件** | USB3.0 性能（SanDisk Extreme） |
| **SSH 目标** | OS |
| **执行命令** | `lsscsi \| grep 'SanDisk  Extreme '`（查找设备）<br>`fio -filename=/<dev> -direct=1 -iodepth 32 -thread -rw=randread -bs=4k ...`（随机读）<br>`fio -filename=/<dev> -direct=1 -iodepth 32 -rw=randwrite -bs=4k ...`（随机写） |
| **阈值** | 随机读 > 900 IOPS，随机写 > 15 IOPS |

**PASS 判定**: 随机读 IOPS > 900 且随机写 IOPS > 15

**FAIL 判定**:
- 设备未找到
- fio 执行失败
- 读 IOPS ≤ 900 或写 IOPS ≤ 15

**硬件故障分析**: USB3.0 端口性能下降、设备型号错误、fio 未安装、USB 传输速率问题

---

### 19-1~19-8 日志/状态检查组

这 8 个测试用例用于检查 BMC 和 OS 的日志与传感器状态，检测是否存在硬件错误记录。

| ID | 模块名 | 检测目标 | SSH 目标 | 执行命令 | PASS 条件 | FAIL 条件 |
|----|--------|---------|---------|---------|----------|----------|
| 19-1 | BMC_DMESG_CHECK | BMC 内核日志 | BMC | `dmesg` | 无黑名单关键词 | 发现黑名单词 |
| 19-2 | BMC_MESSAGE_CHECK | BMC 系统日志 | BMC | `cat /var/log/messages` | 无黑名单关键词 | 发现黑名单词 |
| 19-3 | BMC_SEL_INFO_CHECK | BMC SEL | BMC | `ipmitool sel elist` | 无黑名单关键词（白名单过滤） | 发现黑名单词 |
| 19-4 | BMC_Customoem_sel_CHECK | BMC OEM SEL | BMC | `ipmitool alioem sel` | 无黑名单关键词 | 发现黑名单词 |
| 19-5 | OS_DMESG_CHECK | OS 内核日志 | OS | `dmesg` | 无黑名单关键词 | 发现黑名单词 |
| 19-6 | OS_MESSAGE_CHECK | OS 系统日志 | OS | `tail -500 /var/log/messages` | 无黑名单关键词（白名单过滤） | 非白名单黑名单词 |
| 19-7 | OS_SEL_INFO_CHECK | OS SEL | OS | `ipmitool sel elist` | 无黑名单关键词（白名单过滤） | 发现黑名单词 |
| 19-8 | SDR_DUMP_MEGA | SDR 传感器状态 | OS | `ipmitool sdr list` | 所有传感器 ok/ns | 任何传感器异常状态 |

**关键黑名单模式**（部分）:
- GPU: `XID 48/81/54/63/64/79`, `GPU has fallen off the bus`
- 电源: `power predictive failure`, `Power fault`
- 温度: `Temperature above threshold`
- 存储: `Media error`, `I/O error`, `scsi hang`
- 内存: `correctable error`, `Machine check events`
- 网络: `transmit timed out`
- 系统: `CMCI STORM`, `Blocked for more than`

**硬件故障分析**: BMC 内核错误、驱动故障、硬件错误记录、传感器异常、阈值超限

---

### 20-1~20-2 日志清理组

| ID | 模块名 | 检测目标 | 执行命令 | PASS 条件 | FAIL 条件 |
|----|--------|---------|---------|----------|----------|
| 20-1 | LINUX_EXEC_DMESG_CLEAR | OS dmesg 缓冲区 | `dmesg -C` | returncode=0 | returncode!=0 |
| 20-2 | LINUX_EXEC_SEL_CLEAR | SEL 事件日志 | `ipmitool sel clear` | returncode=0 | returncode!=0 |

**硬件故障分析**: 权限问题、系统冻结、BMC SEL 区域问题、IPMI 通信失败

---

### 21-1 CHECK_SSD_Power_On_Hours

| 属性 | 值 |
|------|-----|
| **文件** | `CHECK_SSD_Power_On_Hours.py` |
| **检测硬件** | SSD 通电时间（标准阈值） |
| **SSH 目标** | OS |
| **执行命令** | `lsscsi \| grep ATA`<br>`smartctl -a /dev/sdX` |
| **阈值** | Power_On_Hours ≤ 800（可通过 `os_ssd_poh_max` 配置） |

**PASS 判定**: 所有 ATA 设备 Power_On_Hours ≤ 800

**FAIL 判定**:
- 未找到 ATA 设备
- smartctl 失败
- 任一设备 Power_On_Hours > 800

**硬件故障分析**: SSD 使用时间过长、smartctl 不可用、SSD 硬件故障

---

## 3. 硬件故障速查表

| 故障类型 | 可能关联的测试项 | 典型 FAIL 表现 |
|---------|----------------|---------------|
| **I2C 总线故障** | 4-1, 15-8, 15-9 | 设备扫描为空、Chip ID 读取失败、EEPROM 无响应 |
| **NIC MAC 烧录失败** | 4-2, 4-3 | MAC 地址不匹配、ifconfig 找不到 MAC |
| **串口连接异常** | 5-3 | 串口无输出、CentOS release 回显不匹配 |
| **SSD 问题** | 7-1, 9-1, 13-5, 21-1 | POH 超限、FW 版本不匹配、设备未找到 |
| **USB3.0 故障** | 10-1, 18-1 | SanDisk 未识别、bcdUSB 版本错误、IOPS 不达标 |
| **LED 控制失败** | 11-1, 11-2 | IPMI raw 命令执行失败 |
| **RTC 时钟异常** | 12-1, 12-2, 15-4 | 时钟设置失败、时间漂移 ≥ 5s/60s |
| **BMC 固件缺失** | 13-1, 13-2, 13-3 | 版本字段缺失、用户不存在、IPMI 信息不全 |
| **FRU 未烧录** | 14-1, 14-3 | FRU 字段缺失、制造日期写入失败 |
| **BMC CPU/RAM 故障** | 15-2, 15-3 | cpuinfo 异常、MemTotal = 0 |
| **CPU/内存规格异常** | 15-5, 15-6 | dmidecode 字段缺失、模组数量不足 |
| **温度传感器异常** | 15-7 | 传感器值超限、传感器缺失 |
| **FPGA 故障** | 15-8, 16-1 | Chip ID 无效、PCIe 设备不足 |
| **PCIe 链路问题** | 16-1 | LnkSta 不达标、设备数 < 2 |
| **网络带宽不足** | 17-2 | iperf3 带宽 < 900 Mbit/s |
| **日志中有错误** | 19-1~19-7 | dmesg/messages/SEL 匹配黑名单 |
| **传感器状态异常** | 19-8 | SDR 状态为 cr/nr/lnr/lcr/ucr/unr |
