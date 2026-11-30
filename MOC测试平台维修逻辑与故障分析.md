# MOC 测试平台维修逻辑与故障分析

> 版本：v1.0  
> 编制时间：2026-10-22  
> 适用平台：MOC 测试平台（`run_test.py` / `TestRunner.py`）  
> 适用范围：MOC 1.5 FCT（24 项启用用例）、MOC 2.0 FCT（33 项启用用例）、KK 离线整机测试（MOC 1.5 / MOC 2.0）  
> 依据：`config/test_plan_v1.5.yaml`、`config/test_plan_v2.0.yaml`、`MOC1_5_FCT/`、`MOC2_0_FCT/`、`run_test.py`、`TestRunner.py`、`util/html_report.py`  
> 配套流程图：
> - `MOC1.5_FCT维修逻辑流程图.png`
> - `MOC2.0_FCT维修逻辑流程图.png`
> - `KK离线整机测试维修逻辑流程图.png`

---

## 1. 目的、角色与安全边界

本文用于测试项 FAIL / SKIP / ERROR 后的**定位、分类、处理、复测与升级维修**，面向三类角色：

| 角色 | 职责 | 可执行动作 |
|------|------|-----------|
| 测试操作员（L1） | 执行测试、观察人工确认项、恢复工装环境 | 换线/换口、重插夹具、重启测试服务、重新扫码 |
| 测试工程师（L2） | 分析报告与日志、判定环境/配置/产品问题 | 修改测试配置、重烧 FRU/MAC（授权）、单用例复测 |
| 维修工程师（L3/L4） | 拆装、测点、换件、返修 | 更换 SSD/内存/风扇/电源/MOC/FPGA/板卡，返修 |

**安全边界（必须遵守）**：

1. 禁止平台自动执行烧录、刷 BIOS、重启被测服务器；相关动作必须由授权人员人工完成。
2. 禁止在未保留失败现场（报告、用例日志、dmesg/SEL、kklog）前清理或重跑。
3. 禁止用“反复重试”掩盖稳定复现的硬件问题；同一用例连续 2 次 FAIL 即升级。
4. SKIP / WARN / UNKNOWN 不等于 PASS，必须给出书面处置结论后才能放行。

---

## 2. 统一证据链与排障入口

### 2.1 证据位置

| 证据 | 位置 | 用途 |
|------|------|------|
| FCT 报告 | `logs/MOC1_5_runs/<SN>_<时间戳>/test_report.html`；`logs/MOC2_0_runs/<SN>_<时间戳>/test_report.html`；根目录 `logs/test_report.html` 为最新副本 | 查看总体结果、MESSAGE、序列号 |
| FCT 用例日志 | 同一轮次目录下各用例日志 | 查看完整命令、returncode、stdout/stderr、`[CONFIRM]` 记录 |
| KK 报告 | `logs/MOC1_5_kk_run|MOC2_0_kk_run/<SN>_<时间戳>/KKtest_report.html` | 按测试步骤顺序查看每步 Result、耗时、ErrorMessage、日志摘要 |
| KK 原始日志 | 同目录 `kklog/TestReport.yaml`、`kk_process.yaml`、`<用例名>.log`、`kkout` | 失败用例的原始证据；`TestReport.yaml` 是逐步结果源 |
| SN 绑定 | `data/sn_bind/sn_bind.csv`、`binding_<SN>.yaml` | 追溯 SN、测试模式、FCT/KK 结果与日志目录 |
| 物料记录 | `data/material/material_<SN>_<时间戳>.json`、`material_log.csv` | 放行/维修追溯 |
| 调试输出 | 控制台 `run_test.py` 输出（`[KK]` 前缀、诊断信息） | 启动失败、超时、拉取失败的第一现场 |

### 2.2 标准排障五步

1. **读报告**：定位失败用例 ID、MESSAGE 首行、Result（FAIL/SKIP/WARN/ERROR）。
2. **取证**：打开该用例日志，记录完整报错、returncode、命令、设备节点；KK 追加 `TestReport.yaml` 与 `<用例名>.log`。
3. **分类**：按第 3 章 A/B/C/D 分类，判断是环境、配置、硬件还是日志问题。
4. **处理**：按分项表执行最小必要动作，一次只变更一个变量。
5. **复测**：FCT 单用例复测；KK 必须整机复测。记录处理人与复测结果。

### 2.3 结果语义

| 结果 | 含义 | 处置要求 |
|------|------|---------|
| PASS | 判定条件全部满足 | 正常放行 |
| FAIL | 命令成功但判定不满足，或关键命令失败 | 必须定位并维修/处置 |
| SKIP | 前置条件不满足（工具缺失、设备未枚举、服务不可达等） | 不等于通过；需评审并补齐条件后重测 |
| WARN | 非阻断异常（平台按配置产生） | 记录并评估是否影响放行 |
| ERROR | 用例执行异常（Python/连接/解析异常） | 先排查平台与环境，再判定产品 |
| UNKNOWN | KK 报告无法解析出 FinalResult | 按 FAIL 处理，保留证据并人工复核 |

---

## 3. 通用故障分类与首查顺序

| 类别 | 典型报错特征 | 首查对象 | 常规处理 | 升级条件 |
|------|-------------|---------|---------|---------|
| **A 环境/连接** | SSH 超时/拒绝；`ipmitool ... 失败`；`iperf3 服务未启动`；`连接不可达` | 网线/交换机/IP、BMC 与 OS 状态、服务进程、防火墙 | 恢复网络与服务；换线换口；重启 iperf3；重试 | 同一环境问题跨 SN 复现，或恢复后仍失败 |
| **B 配置/烧录** | FRU 字段缺失、Mfg Date 写入失败、MAC 全零/写入失败、RTC 偏差、SSD 固件不符 | FRU/EEPROM、写保护、BMC 版本、固件版本、RTC 电池 | 授权后重烧/升级/校时；恢复 BMC 配置 | 重烧两次仍失败，或 EEPROM 读写异常 |
| **C 硬件/信号** | PCIe 未枚举/LnkCap 缺失、FPGA 检查失败、LED 异常、温度/SDR 异常、SSD POH 超限 | 插接、供电、时钟、散热、线缆、器件 | 重插/换线/换槽/改善散热；必要时换件 | 处理后仍复现，直接转 L3/L4 |
| **D 日志/整机** | dmesg/messages/SEL 命中黑名单；清理失败；KK 压力下死机/重启 | 日志命中行、BMC SEL、压力测试阶段 | 溯源修复后清理日志；整机复测 | 命中硬件错误且可复现 |

**判定顺序建议**：

1. 先看是否**批量失败**：多用例同时 SSH/IPMI 失败，优先按 A 类处理，不要先换卡。
2. 再看是否**功能域集中**：PCIe 相关多项失败 → C 类；FRU/MAC/RTC 集中 → B 类。
3. 最后看**日志类**：dmesg/SEL 命中需回溯到具体设备/驱动，不能只清日志了事。
4. 跨 SN 复现同一报错 → 优先怀疑工装/环境/平台；单 SN 复现 → 优先怀疑该卡/整机。

---

## 4. 通用维修决策流程

与三张流程图一致，核心决策链如下：

```
FAIL/SKIP → 保留证据 → A/B/C/D 分类 → 最小修复 → 单用例复测
   ├─ PASS → 返回原计划继续（FCT）/ 整机复测（KK）
   └─ FAIL → 升级维修（工装→线缆→部件→返修）→ 再复测
```

关键规则：

- **环境类不换件**：先恢复 SSH/IPMI/网络/服务，再判定产品。
- **配置类可重试一次**：重烧/校时后必须复测同一用例；连续两次失败转硬件复核。
- **硬件类不反复重试**：PCIe/FPGA/LED/温度/SDR 异常，重插一次无效即升级。
- **日志类必须溯源**：清理 dmesg/SEL 只能作为复测前动作，不能作为修复结论。
- **KK 不以单项结果放行**：任一 KK 用例 FAIL 或 UNKNOWN，修复后必须整机重跑。

---

## 5. MOC 1.5 FCT 测试项报错与维修

### 5.1 范围与执行顺序

- 启用 24 项，按 `test_plan_v1.5.yaml` 顺序执行；`24 IPERF_SERVER_ON_PC` 位于 14/15 之前；`25 CHECK_POWER_OFF_OS` 当前注释未启用。
- 全部用例 `fail_continue=true`，单项 FAIL 不应中断后续项；若出现中断，按平台异常处理，保留控制台输出。
- 详细流程图见 `MOC1.5_FCT维修逻辑流程图.png`。

### 5.2 分项报错与维修表

| ID / 用例 | 关键报错信息 | 原因分析 | 处理方式 | 复测 / 升级 |
|-----------|-------------|---------|---------|------------|
| 1 Power_cable_check | `电源线检查命令失败: ...`；raw `6 0x52 1 0xc0 1 0x1c` 返回非 0 | 电源线未接/松动；PSU 未上电；BMC/IPMI 通道异常 | 检查电源线两端与 PSU 指示；确认 BMC 可登录；重跑单项 | 换线/换 PSU；BMC 异常转维修 |
| 2 UPDATE_MAC_FOR_RJ45_AND_SFP_25G | `eeupdate64e 不存在或不可执行`（SKIP）；`MAC 更新失败 (returncode=...)` | 工具缺失/无执行权限/分区 noexec；NIC 写保护或未识别 | 确认工具路径与执行权限；检查网卡枚举；重跑 | 更换 NIC/MOC；SKIP 必须评审 |
| 3 CHECK_POWER_OFF_MOC | `MOC 仍然在线(ping 通), 关机未完成` | OS 未完成关机；网络仍可达；BMC 电源状态异常 | 确认 OS shutdown 完成；查 BMC 电源状态；人工下电 | 电源管理异常转维修；禁止平台自动重启 |
| 4 RTC_CLOCK_SET_MOC | `RTC 设置失败`；`无法读取 OS 时间`；`RTC 时间偏差 ... >= 60s` | 权限不足；hwclock 不可用；RTC 电池耗尽/晶振异常 | 手动校时并 `hwclock -w`；换电池；复测 | RTC 芯片/电池维修 |
| 5 VPD_CHECK_FOR_CPU_BOARD | `FRU 0 读取失败`；`CPU Board FRU 缺失字段: ...` | FRU 未烧录；EEPROM 异常；BMC I2C 读取失败 | 授权后重烧 FRU；检查 I2C/EEPROM；复测 | 换 CPU 板/EEPROM 维修 |
| 6 VPD_CHECK_FOR_FPGA_BOARD | `FRU 1 读取失败`；`FPGA Board FRU 缺失字段: ...` | FPGA FRU 未烧录；EEPROM/I2C 链路异常 | 授权后重烧 FRU；检查 FPGA 板 FRU 链路；复测 | 换 FPGA 板/返修 |
| 7 SET_MFG_DATE | `当前硬件不支持此命令,跳过`；`SET_MFG_DATE 失败` | BMC 不支持该 raw；写保护；EEPROM 故障 | 确认 BMC 版本与命令支持；解除写保护；SKIP 需技术签署 | EEPROM/BMC 维修 |
| 8 CHECK_MAC_OVER_IE_LAN | `ipmitool lan print 失败`；`MAC 地址无效` | LAN 通道未配置；MAC 全零；BMC 网络栈异常 | 配置 LAN 通道；检查专用网口与链路；复测 | BMC 维修 |
| 9 SCAN_PCI_DEVICE_SERVER_OS | `lspci 执行失败`；`未检测到 PCIe 设备信息` | PCIe 插槽/设备/BIOS 枚举/驱动异常 | 重插卡；查 BIOS PCIe 设置；换槽复测 | 换卡/主板维修 |
| 10 SCAN_PCI_DEVICE_MOC_OS | `lspci 执行失败`；`PCIe 设备数量异常: ...` | MOC 未插紧；FPGA 未初始化；lane 故障 | 重插 MOC；检查供电与时钟；复测 | 换 MOC/FPGA |
| 11 CHECK_RUN_RESULT_FOR_MOC_PCIE_TEST | `未找到 PCIe 测试脚本目录`；`测试目录 ... 为空`；`未检测到网络/FPGA PCIe 设备`（均为 SKIP） | 脚本未部署；设备未枚举 | 部署测试脚本；确认 lspci 设备；SKIP 需评审 | 设备未枚举按 10 处理 |
| 12 CHECK_RUN_RESULT_FOR_SERVER_PCIE_TEST | `未检测到 PCIe 设备`（LnkCap 数为 0） | 插槽/设备/BIOS 未枚举 | 换槽/重插/查 BIOS；复测 | 主板/设备维修 |
| 13 IPERF_SERVER | `iperf3 服务端启动失败` | iperf3 缺失；5201 被占用；权限问题 | 确认 iperf3 可执行；查端口占用并清理后启动 | 修复系统/重装（授权） |
| 24 IPERF_SERVER_ON_PC | `iperf3 服务启动失败`；`启动后未检测到进程` | 本机路径错误；端口占用；防火墙拦截 | 检查 `D:\iperf3.20\iperf3.exe`；结束残留进程；放行 5201 | 重装 iperf3（授权） |
| 14 IPERF_TEST_MOC_RJ451 | `iperf3 服务端 ... 不可达, 跳过`；`iperf3 执行失败`；`未解析出带宽`；`带宽不足: ... < 900` | 网线/交换机/PHY；服务端未启动；协商为百兆 | 换线换口；确认服务端；查网口速率；复测 | 换 NIC/MOC |
| 15 IPERF_TEST_MOC | 同上（SFP 25G 链路） | SFP/光模块/线缆/协商异常 | 清洁/更换模块与线缆；确认链路速率；复测 | 换模块/卡 |
| 16 FPGA_IMAGE_CHECK_MOC | `FPGA 镜像检查失败 N 项: ...` | FPGA 未烧录/版本不符；IPMI raw 失败；FPGA 不在总线 | 核对镜像与版本；授权后重烧；复测 | 返修 |
| 17 IE_SEND_TEMP_TO_CPLD | `ipmitool 温度读取失败`；`未解析到温度数据`；`温度检查异常 N 项` | 传感器/风扇/散热器/环境温度异常 | 检查风扇与散热；记录具体传感器；复测 | 换传感器/风扇/板 |
| 18 DMESG_CHECK | `dmesg 执行失败`；`dmesg 黑名单命中 N 行` | 驱动/PCIe/网卡/存储/电源错误 | 按命中行定位来源；修复后清理 dmesg 复测 | 换件/返修 |
| 19 SEL_INFO_CHECK_MOC | `ipmitool sel list 失败`；`SEL 异常事件 N 条` | BMC 记录温度/ECC/电源等硬件事件 | 导出 SEL，按传感器/时间定位；处理后清理复测 | BMC/硬件维修 |
| 20 LED_Blink_check | `LED 检查命令失败`；`LED 状态异常/未知` | LED/CPLD/FPGA GPIO/电路异常 | 目检；重插；确认返回 00/04；复测 | 换卡/维修 |
| 21 SDR_DUMP_MOC | `ipmitool sdr list 失败`；`SDR 异常传感器 N 个` | 传感器故障/阈值超限/校准错误 | 读取具体传感器状态；修复后复测 | 换件/BMC 校准 |
| 22 LINUX_EXEC_DMESG_CLEAR | `dmesg -C 失败` | 权限不足/SELinux/只读环境 | 检查权限与安全策略；修复后重试 | 系统修复 |
| 23 LINUX_EXEC_SEL_CLEAR | `SEL 清除失败` | BMC 写保护/通信失败/权限 | 检查 BMC 与权限；重试 | BMC 维修 |

### 5.3 跨项关联与专项提示

- **FRU 组（5/6/7）**：一个 FRU 失败往往连带多个 VPD 项；先确认 I2C/EEPROM 与写保护，再考虑换板。
- **PCIe 组（9/10/11/12）**：区分 Server 侧与 MOC 侧；MOC 侧异常优先重插/换卡，Server 侧异常查插槽/BIOS。
- **网络组（13/24/14/15）**：`24` 是测试机侧服务，失败先查本机进程与路径，不要误判 DUT。
- **日志组（18/19）**：必须引用命中行；仅清理日志不能作为维修完成依据。
- **MOC1.5 专项**：4.9.168 内核需确认 `alimemreg.ko` 已部署，否则 FPGA I2C 相关项（16/20/21 等）可能出现假失败；驱动部署属授权操作。

---

## 6. MOC 2.0 FCT 测试项报错与维修

### 6.1 范围与执行特性

- 启用 33 项，按 `test_plan_v2.0.yaml` 顺序执行；`fail_continue=true`，单项 FAIL 预期继续。
- **已知平台风险**：历史上出现 7-1 FAIL 后中断后续用例的记录，与 `fail_continue=true` 不符。出现时保留控制台输出与轮次目录，按平台缺陷处理，**不要据此判定 DUT 故障**。
- 详细流程图见 `MOC2.0_FCT维修逻辑流程图.png`。

### 6.2 人工确认节点（11-1 / 11-2）

| 项目 | 规则 |
|------|------|
| 触发条件 | LED 命令 returncode=0 且无 stderr 后才弹窗；命令失败**不弹窗**，直接 FAIL |
| 弹窗标题 | 11-1：`Tester确认MOC卡健康指数灯为红灯`；11-2：`Tester确认MOC卡健康指数灯为绿灯` |
| 判定 | YES → PASS；NO / 关闭弹窗 → FAIL |
| 等待 | 无限等待，无超时；必须人工确认后才继续 |
| 展示位置 | 调度器桌面（Web/本机）；`parallel` 用例回退控制台确认 |
| 记录 | 用例日志写入 `[CONFIRM]`；报告 MESSAGE 追加 `人工确认: YES/NO/CLOSED/CONSOLE_*` |
| 操作要求 | 必须目检红/绿灯闪烁后再点击；看不清时按 NO 处理并检查光导/夹具，禁止盲点 YES |
| 无弹窗处理 | 检查调度器桌面会话、窗口是否被遮挡、是否并行执行；确认平台后再重测 |
| 目检失败处理 | 灯色/闪烁异常 → 检查 LED、光导、FPGA/CPLD，按 C 类硬件处理 |

### 6.3 分项报错与维修表

| ID / 用例 | 关键报错信息 | 原因分析 | 处理方式 | 复测 / 升级 |
|-----------|-------------|---------|---------|------------|
| 4-1 I2C_Scan_Test | `命令执行失败，返回码`；`输出为空`；`I2C设备检测失败，总线上未发现设备` | BMC i2c 工具异常；总线器件未上电/接线；BMC 访问受限 | 手动执行 `i2cdetect -y -a -q 1`；检查器件与接线；重测 | 器件/总线维修 |
| 7-1 CHECK_SSD_Power_On_Hours_750 | `lsscsi 执行失败`；`未发现 ATA/SSD 设备`；`SSD Power_On_Hours 检查未通过: ...` | SSD 未识别；POH 超 750；SMART 读取失败 | 确认 SSD 在位/链路；单独 `smartctl -a`；换位复测 | 更换 SSD；同时记录平台 fail_continue 风险 |
| 10-1 USB3_0_CHECK | `lsusb 执行失败`；`未找到 SanDisk 设备...`；`USB3.0 检查未通过` | U 盘未插/插错口；线缆/端口；非 USB3.0 | 插好 SanDisk 夹具；换 USB3.0 口；重测 | 换 U 盘/主板维修 |
| 11-1 LED_POWER_ON | `红色LED打开设置失败 (returncode=...)` | IPMI raw 失败；CPLD/FPGA 异常；LED 电路故障 | 重试命令；人工目检红灯；按确认节点判定 | 换 MOC/维修 |
| 11-2 LED_POWER_OFF | `红色LED关闭设置失败 (returncode=...)` | 同 11-1（关闭方向） | 重试；人工目检绿灯；按确认节点判定 | 换 MOC/维修 |
| 12-1 RTC_CLOCK_SET_Mega | `RTC 时钟设置未通过: ...` | `date -s`/`hwclock -w` 失败；权限；RTC 异常 | 手动校时并写 RTC；检查权限 | RTC/电池维修 |
| 12-2 RTC_CLOCK_CHECK | `读取 OS 时间失败`；`hwclock -r 执行失败`；`hwclock 时间解析失败`；`差异 ... >= 5s` | RTC 未设置/漂移；电池耗尽；hwclock 不可用 | 重新校时；换电池；复测 | RTC 芯片维修 |
| 13-1 FW_VERSION_CHECK | `命令执行失败`；`版本字段缺失或为空: ...` | BMC 固件异常；命令不支持；组件版本缺失 | 核对 `ipmitool alioem version`；恢复/升级 BMC（授权） | BMC 维修 |
| 13-2 CHECK_USER_LIST | `未找到用户 'taobao'` | BMC 用户配置缺失 | 恢复用户配置；重测 | BMC 配置/维修 |
| 13-3 CHECK_IPMI_INFO | `IPMI 信息字段缺失或为空: ...` | BMC 固件/命令异常 | 核对 `mc info`；升级/恢复 BMC | BMC 维修 |
| 13-5 SSD_FW_CHECK | `SSD 固件检查未通过: 未能读取...`；`无设备匹配期望组合 ...` | SSD 型号/固件不符；未升级；SMART 读取失败 | 核对型号与固件组合；授权后升级；重测 | 更换 SSD/返修 |
| 14-1 UPDATE_BOARD_MFG_DATE | `Board Mfg Date 更新未通过: ...` | IPMI raw 写失败；FRU 写保护；BMC 异常 | 检查 BMC 命令与写保护；重试 | EEPROM/BMC 维修 |
| 14-3 FRU_CHECK | `FRU 信息校验未通过: ...` | FRU 字段缺失/为空；未烧录；EEPROM 异常 | 授权后重烧 FRU；检查 EEPROM；重测 | 换板/维修 |
| 15-2 BMC_CPU_CHECK | `model name 字段缺失`；`BogoMIPS 无效`；`Hardware 字段缺失` | BMC CPU 信息异常/固件问题 | 核对 `/proc/cpuinfo`；升级/恢复 BMC | 换 BMC |
| 15-3 BMC_MEM_CHECK | `MemTotal 字段缺失`；`MemTotal 数值无效` | BMC 内存异常/固件问题 | 核对 `/proc/meminfo`；恢复 BMC | 换 BMC |
| 15-4 RTC_CHECK_Mega | `date 执行失败`；`读取 OS 时间失败`；`差异 ... >= 60s` | OS 时间/RTC 偏差；NTP 干扰 | 校时；确认 NTP 策略；复测 | 时钟/电池维修 |
| 15-5 CPU_CHECK | `CPU 字段缺失或为空: ...` | CPU/BIOS/DMI 异常 | 核对 `dmidecode`；重插 CPU；升级 BIOS（授权） | 换 CPU/主板 |
| 15-6 MEMORY_CHECK | `已安装内存少于 2 条`；`Manufacturer/Part Number 为空`；`不一致`；`Maximum Capacity 字段缺失` | 内存数量/混插/规格不一致 | 统一内存条规格与插法；重测 | 换内存/主板 |
| 15-7 SENSOR_TEMP_CHECK | `命令执行失败`；`温度...超范围`；传感器段缺失 | 风扇/散热/环境温度；传感器异常 | 检查风扇与风道；记录具体传感器；复测 | 换风扇/传感器/板 |
| 15-8 FPGA_Chip_ID_Check | `FPGA Chip ID 读取失败: ...` | `moc_i2c_st` 执行失败；I2C/FPGA 异常；权限/路径 | 手动执行脚本；检查 I2C 与 FPGA；复测 | 换 MOC/FPGA |
| 15-9 READ_WRITE_EEPROM_Mega | `命令执行失败`；`命令无返回值` | EEPROM 访问异常；IPMI raw 失败 | 重试；检查 BMC/EEPROM；复测 | 换卡/返修 |
| 16-1 SCAN_PCI_DEVICE_Mega_OS | `命令执行失败`；`未解析到 PCI 设备`；`x8 设备不足 2 个` | PCIe 链路协商异常；插槽/设备；BIOS | 重插/换槽；查 BIOS；确认 LnkSta 8GT/x8 | 换卡/主板 |
| 17-2 IPERF_TEST_Mega_switch_port | `iperf3 不存在`；`iperf3 执行失败`；`未解析出带宽`；`带宽不足 ... < 900` | 测试机服务未起；网口/交换机；DUT iperf3 缺失 | 启动测试机 iperf3；查网口/交换机；换线复测 | 换 NIC/主板 |
| 18-1 USB3_0_TEST | `未找到 SanDisk Extreme USB3.0 设备`；`fio 执行失败或无 IOPS`；`IOPS 不达标` | U 盘/端口/性能不足 | 换 U 盘与端口；确认 USB3.0；复测 | 主板维修 |
| 19-1 BMC_DMESG_CHECK | `命令执行失败`；`dmesg 命中黑名单: ...` | BMC 内核/硬件错误 | 按命中行定位；修复后复测 | BMC 维修 |
| 19-2 BMC_MESSAGE_CHECK | `messages 命中黑名单: ...` | BMC 系统日志异常 | 按命中行定位；修复后复测 | BMC 维修 |
| 19-3 BMC_SEL_INFO_CHECK | `SEL 命中黑名单: ...` | BMC 硬件事件（温度/电源/ECC） | 导出 SEL 定位；处理后清理复测 | 硬件维修 |
| 19-5 OS_DMESG_CHECK | `dmesg 命中黑名单: ...` | OS 驱动/PCIe/存储/网络错误 | 溯源修复；清理后复测 | 换件/返修 |
| 19-6 OS_MESSAGE_CHECK | `messages 命中黑名单: ...` | OS 服务/驱动/硬件异常 | 溯源修复；清理后复测 | 换件/返修 |
| 19-7 OS_SEL_INFO_CHECK | `SEL 命中黑名单: ...` | BMC 硬件事件 | 导出 SEL 定位；处理后复测 | 硬件维修 |
| 20-1 LINUX_EXEC_DMESG_CLEAR | `dmesg -C 执行失败` | 权限/安全策略 | 修复权限；重试 | 系统修复 |
| 20-2 LINUX_EXEC_SEL_CLEAR | `ipmitool sel clear 执行失败` | BMC 写保护/通信异常 | 检查 BMC 与权限；重试 | BMC 维修 |
| 21-1 CHECK_SSD_Power_On_Hours | `lsscsi 执行失败`；`未发现 ATA/SSD 设备`；`SSD Power_On_Hours 检查未通过: ...` | SSD 老化（POH > 800）；未识别；SMART 失败 | 更换 SSD；核对 POH；复测 | 更换 SSD |

> 说明：20-2 清除后 SEL Entries 可能仍为 1（Log area reset/cleared），属于 BMC 日志机制正常现象，不应误判为清除失败。

### 6.4 历史问题与重新启用前检查

- 历史关注：4-2/4-3（写保护）、5-3、12-2、13-5、15-8、17-2、19-4/19-5；其中 4-2/4-3/5-3/19-4 当前未启用。
- 重新启用或复测这些项前，先核对平台/环境修复状态，避免把工具/配置问题判为卡故障。
- 7-1 FAIL 后若出现中断，按平台缺陷上报；不要通过修改 `fail_continue` 或跳过用例来“规避”。

### 6.5 跨项关联

- **FRU/日期组（14-1/14-3）**：与 SN 绑定注入的 `MOCcard_SN` 一并核对，避免误写/漏写。
- **RTC 组（12-1/12-2/15-4）**：先设置再校验；12-2 阈值 5s，15-4 阈值 60s。
- **SSD 组（7-1/13-5/21-1）**：POH、固件、SMART 三项交叉验证；更换 SSD 后必须重跑整组。
- **LED 组（11-1/11-2）**：命令成功但目检失败 → 按硬件处理；命令失败 → 不弹窗直接 FAIL。
- **PCIe/日志组（16-1/19-5/19-6）**：x8 不足常伴随 dmesg 链路错误，需联合定位。

---

## 7. KK 离线整机测试报错与维修

### 7.1 流程与阶段划分

```
SN 绑定/复用 → 检查测试包 → 清理环境 → 启动 kk.pyc → 轮询
→ 进程结束 → 拉取 kklog → 解析 TestReport → 生成 KKtest_report.html → 放行/维修
```

- MOC1.5 启动前额外清理 CMCI（`/var/log/messages` 轮转）与 SEL，避免历史事件造成误判。
- 详细流程图见 `KK离线整机测试维修逻辑流程图.png`。

### 7.2 平台/阶段级报错与处理

| 阶段 | 关键报错 / 现象 | 原因分析 | 处理方式 | 升级 |
|------|----------------|---------|---------|------|
| SN 绑定 | 绑定失败、SN 为空 | 扫码枪/FRU 注入/复测阻断 | 重新扫码；检查扫码枪与 FRU；确认 SN 未处于已绑定状态 | 平台/工装维修 |
| 配置 | `未配置 kk_host...` | 配置文件缺失 | 配置 `kk_host` 后重试 | 平台维护 |
| 部署检查 | `目录不存在` / `为空目录`；`自动部署失败` | 测试包缺失；网络/磁盘/权限 | 自动部署或 `--mode deploy`/手工放置；检查空间与权限 | 平台/网络维修 |
| 环境清理 | `kklog 清理后仍有 N 个文件残留`；CMCI/SEL 清理失败 | 残留进程占用；权限；BMC 通信 | 手工结束 kk 进程后清理；确认目录为空 | 平台维护 |
| 启动 | `进程未启动` + `diagnose_kk_start` 诊断 | python/命令/权限/依赖/磁盘不足 | 按诊断修复（kkout tail、python 版本、目录、空间、权限）；重试一次 | 仍失败转人工，禁止自动重启 DUT |
| 轮询 | `超时: 超过 48 小时仍未结束`；kkout 长时间无进展 | 测试卡死/长测/进程假死 | 抓取 kkout、kk_process.yaml、现有 kklog；人工判断后重跑 | 禁止自动重启；必要时人工处理 |
| 拉取 | `SFTP 拉取失败`；`tar+fetch 异常` → 逐文件兜底 | 网络抖动；磁盘；特殊文件名 | 自动兜底拉取 14 类关键文件；仍失败则手工 scp | 网络/平台维修 |
| 报告 | `报告生成跳过: 无有效测试报告数据`；TestReport 缺失 | 测试未完成；结果文件丢失 | 回读远程 `TestReport.yaml`/kklog；保留 kkout；重跑 | 平台维护 |
| 结果 | TestReport 无效；结果为 `UNKNOWN` | 报告损坏/无 FinalResult | 人工解析报告；UNKNOWN 按 FAIL 处理 | 平台/测试工程师复核 |

> 注意：整体 tar 拉取成功后会清理 DUT 上的远程 `kklog`；本地 `logs/MOC*_kk_run/<SN>_<时间戳>/` 是唯一证据，必须归档，不得在判定前删除。

### 7.3 KK 用例级 FAIL 与维修方向

| KK 用例 / 日志 | 典型失败表现 | 原因分析 | 处理方式 | 升级 |
|----------------|-------------|---------|---------|------|
| InitCheckTest | 环境/配置检查失败（BMC/OS、FRU/SN、工具链、权限、依赖） | 测试环境未就绪或包不完整 | 恢复环境与配置；校验测试包；整机重跑 | 平台维护 |
| CpuPerfTest | CPU 性能低于阈值、降频 | 散热不足、BIOS 设置、CPU 异常 | 清灰/换风扇/硅脂；复核 BIOS 性能策略 | 换 CPU/散热模组 |
| MemPerfTest | 内存带宽/延迟异常 | 内存条混插/规格不一致/插法错误 | 统一内存条并按规定插法重装 | 换内存/主板 |
| StoragePerfTest | SSD 读写性能不达标 | SSD 老化/固件/链路降速 | 核对 SMART/固件；换线换位复测 | 更换 SSD |
| StorageStressTest | 压力下掉盘、I/O 超时、SMART 异常 | SSD/背板/线缆/供电不稳定 | 换线/换背板/换 SSD；查 dmesg | 返修 |
| CpuCTCStressTest | 压力下死机/重启/校验失败 | 供电/散热/CPU 稳定性 | 检查电源与散热；复测 | 换 CPU/电源/主板 |
| DynamicStress | 动态负载下异常 | 电源动态响应/散热/整机稳定性 | 检查电源与风道；复测 | 换电源/整机返修 |
| SinePowerStress | 电源波动下重启/掉电 | PSU 余量不足/电源故障 | 换 PSU/PDU；确认供电 | 电源/整机返修 |
| Moc2StressTest | MOC2 压力测试失败 | MOC/FPGA/链路/散热 | 重插/换 MOC/FPGA；查日志 | 返修 |
| dmesg / messages | 黑名单命中（PCIe/存储/网络/电源） | 驱动或硬件错误 | 按命中行溯源；修复后整机重跑 | 换件/返修 |

### 7.4 KK 复测与放行规则

1. 任一用例 FAIL 或 UNKNOWN：修复后必须**整机重跑**，不得用单项结果替代。
2. 重跑前清理 `kklog`/`kkout`/残留进程；MOC1.5 额外清 CMCI 与 SEL。
3. 重跑后核对 `TestReport.yaml` 的 FinalResult 与逐步结果；`KKtest_report.html` 归档。
4. 同一 FAIL 连续 2 次：升级 L3/L4，禁止继续无变更重跑。
5. SN 绑定失败或测试未实际完成时，平台会释放绑定；重新扫码后再测。

---

## 8. 维修分级、复测与闭环

### 8.1 维修分级

| 等级 | 典型动作 | 示例 |
|------|---------|------|
| L1 操作员 | 工装/线缆/夹具/服务恢复 | 换网线、换 USB 口、重启 iperf3、重新扫码 |
| L2 测试工程师 | 配置/烧录/版本核对/单用例复测 | 重烧 FRU/MAC、校时、升级 SSD 固件（授权）、分析日志 |
| L3 维修工程师 | 拆装/换件/测点 | 换 SSD/内存/风扇/电源/线缆/背板 |
| L4 返修 | 板卡/FPGA/BMC/整机返修 | MOC/FPGA/CPU 板返修，整机返厂 |

### 8.2 复测准入与放行

- **FCT 放行**：启用用例全部 PASS；SKIP 必须有书面评审结论；报告、日志、SN 绑定、物料记录齐全。
- **KK 放行**：FinalResult=PASS；`KKtest_report.html` + `kklog` 归档；所有历史 FAIL 已修复并整机重跑通过。
- **复测有效性**：环境已恢复、只变更一个变量、失败现场已保留；否则复测结果不作为放行依据。
- **连续失败**：同一用例/同一 KK 项连续 2 次 FAIL → 升级；更换部件后需做关联项回归（如换 SSD 后重跑 7-1/13-5/21-1）。

### 8.3 维修记录模板

| 字段 | 内容 |
|------|------|
| SN / 轮次目录 |  |
| 测试类型 | MOC1.5 FCT / MOC2.0 FCT / KK |
| 失败项与 MESSAGE |  |
| 分类（A/B/C/D） |  |
| 根因 |  |
| 处理动作与授权人 |  |
| 复测结果（次数/结论） |  |
| 维修人 / 日期 |  |

---

## 9. 附录

### 9.1 常用只读诊断命令

> 以下命令仅用于定位，不包含烧录/重启动作。

```bash
# 连接与环境
ssh root@<DUT_IP>
ipmitool mc info
ipmitool fru print 0
ipmitool fru print 1
ipmitool sel elist
ipmitool sdr list

# PCIe / 系统
lspci -vv
dmesg | tail -100
date; hwclock -r
lsblk; lsscsi
smartctl -a /dev/sdX
lsusb -t

# 网络
ip addr
ethtool <iface>
ss -lntp | grep 5201
```

```bash
# KK 现场（DUT）
ps aux | grep kk.py | grep -v grep
tail -30 /home/kk/kingkong_3.6.34-48/kkout
cat /home/kk/kingkong_3.6.34-48/kklog/kk_process.yaml
ls -l /home/kk/kingkong_3.6.34-48/kklog
```

### 9.2 报告字段速查

| 字段 | 说明 |
|------|------|
| 序列号 S/N | 扫码绑定的 `MOCcard_SN`；debug 模式无绑定则为空/unknown |
| MESSAGE | 失败原因；人工确认项追加 `人工确认: YES/NO/CLOSED/CONSOLE_*` |
| Result | PASS/FAIL/SKIP/WARN/ERROR |
| KK 用例字段 | Result、StartTime、EndTime、ErrorMessage、日志最后 20 行摘要 |
| FinalResult | KK 总体结果，决定放行/返修 |

### 9.3 变更记录

| 版本 | 日期 | 说明 |
|------|------|------|
| v1.0 | 2026-10-22 | 首版：MOC1.5 FCT、MOC2.0 FCT、KK 离线整机维修逻辑与故障分析；配套三张流程图 |
