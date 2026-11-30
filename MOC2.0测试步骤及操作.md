# MOC2.0 FCT 测试步骤及操作

> 依据：`config/test_plan_v2.0.yaml`（按 testplan 顺序，仅列启用测试项，共 33 项）
> 用例目录：`MOC2_0_FCT/`
> 说明：测试项由测试平台自动执行（`run_test.py` 统一调度），"作业内容"为平台自动操作与人工配合操作的文字描述；"图示（实拍照片）"列按需求不提供，操作以文字描述为准。

---

## 一、通用前置条件

1. DUT 已上电，BMC（默认 192.168.70.12）与 OS（默认 192.168.70.110）网络可达（配置见 `config/env/dev.yaml`）。
2. USB3.0 夹具（SanDisk U 盘）已插入；SSD、网线等工装就位（涉及 10-1、17-2、18-1）。
3. 测试机与 DUT 交换机链路连通，测试机已放置 iperf3（默认 `D:\iperf3.20\iperf3.exe`）（涉及 17-2）。
4. formal 模式测试前须用扫码枪绑定 SN（SN 注入 FRU 字段 MOCcard_SN，并写入 test_report.html 序列号栏）。
5. 执行入口：控制机运行 `run_test.py` 并选择 MOC2.0 FCT（或 CLI：`py -3.9 run_test.py --suite v2.0`）；测试计划 `fail_continue=true`，单项 FAIL 不中断后续测试项。

---

## 二、作业步骤

| 步骤 | 作业内容 | 控制点 | 作业要求 |
|------|----------|--------|----------|
| 4-1 | I2C_Scan_Test：自动 SSH 登录 BMC，执行 `/usr/sbin/i2cdetect -y -a -q 1` 扫描 I2C 总线 1 上的设备 | BMC 网络可达；扫描输出非空且含设备地址 | 输出含有效 I2C 设备地址（十六进制）为 PASS；命令失败、输出为空或无数字字符为 FAIL（排查 I2C 总线/器件） |
| 7-1 | CHECK_SSD_Power_On_Hours_750：自动枚举 ATA 设备（`lsscsi \| grep ATA`），逐个执行 `smartctl -a /dev/sdX` 读取 SMART 属性 9（Power_On_Hours） | 能枚举到 ATA 设备；POH 数值可解析 | 所有 ATA 设备 POH ≤ 750（`os_ssd_poh_max_750` 可配）为 PASS；超限、未找到设备或 smartctl 失败为 FAIL |
| 10-1 | USB3_0_CHECK：测试前插好 USB3.0 夹具（SanDisk U 盘）；自动执行 `lsusb \| grep SanDisk` 查找设备，并对每台设备执行 `lsusb -v -s bus:dev \| grep bcdUSB` 校验 USB 版本 | SanDisk 设备已被 OS 识别；bcdUSB 版本值 | 存在 SanDisk 设备且 bcdUSB = 3.00 为 PASS；未找到或版本非 3.00（插错端口/非 USB3.0）为 FAIL |
| 11-1 | LED_POWER_ON：自动执行 `ipmitool raw 0x3e 0x01 0x00 0x4c 0xa5 0x01 0x01 0x00 0x01 ...` 点亮 MOC 卡健康指数灯（红）；命令成功后弹出确认框"Tester确认MOC卡健康指数灯为红灯"，人工目检确认 | 命令返回码 0 且无 stderr；目检健康指数灯为红色闪烁 | 命令返回码非 0 或 stderr 有报错直接 FAIL（不弹窗）；命令成功且点 YES 为 PASS；点 NO/关闭弹窗为 FAIL；弹窗无限等待，必须确认后才执行下一步 |
| 11-2 | LED_POWER_OFF：自动执行 `ipmitool raw 0x3e 0x01 0x00 0x4c 0xa5 0x01 0x01 0x01 0x01 ...` 关闭红灯（恢复正常绿灯）；命令成功后弹出确认框"Tester确认MOC卡健康指数灯为绿灯"，人工目检确认 | 命令返回码 0 且无 stderr；目检健康指数灯为绿色闪烁 | 判定规则同 11-1（命令失败直接 FAIL；YES→PASS、NO/关闭→FAIL） |
| 12-1 | RTC_CLOCK_SET_Mega：自动基于当前时间设置系统时间（`date -u -s`）、写入 RTC（`hwclock -w`）、`date` 确认 | 3 条命令返回码 0 且无 stderr | 三条命令全部成功为 PASS；任一失败为 FAIL（排查 RTC 电池/权限） |
| 12-2 | RTC_CLOCK_CHECK：自动读取 OS 时间（`date +%s`）与 RTC 时间（`hwclock -r`），计算两者差异 | hwclock 可读、时间可解析；差异秒数 | OS 与 RTC 时间差异 < 5s 为 PASS；≥5s 或读取失败为 FAIL（RTC 漂移/未设置） |
| 13-1 | FW_VERSION_CHECK：自动 SSH 登录 BMC 执行 `ipmitool alioem version`，校验 BMC1/BIOS1/PCB1/CPLD1/FPGA1 版本 | 5 个组件 Version 字段齐全且非空 | 全部齐全非空为 PASS；任一缺失或为空为 FAIL |
| 13-2 | CHECK_USER_LIST：自动执行 `ipmitool user list 1` 并解析用户列表 | 用户 taobao 存在 | 用户列表含 taobao 为 PASS；未找到为 FAIL |
| 13-3 | CHECK_IPMI_INFO：自动执行 `ipmitool mc info` | Device Revision / Firmware Revision / IPMI Version 三字段齐全非空 | 三字段齐全为 PASS；任一缺失或为空为 FAIL |
| 13-5 | SSD_FW_CHECK：自动枚举 ATA 设备并 `smartctl -a` 读取型号与固件版本，校验期望组合：INTEL SSDSCKJB240G7 + N2010112 或 INTEL SSDSCKKB240G8 + XC311102 | 型号与固件版本组合匹配 | 任一设备匹配期望组合为 PASS；无匹配为 FAIL（固件未升级时先执行升级流程） |
| 14-1 | UPDATE_BOARD_MFG_DATE：自动计算当前时间相对 1996/01/01 的分钟数（小端），写入 CPU(FRU0)、FPGA(FRU1) 的 Board Mfg Date（offset 0x3B 0x00） | 两条 `ipmitool raw 0x0a 0x12 ...` 返回码 0 且无 stderr | 两条命令均成功为 PASS；任一失败为 FAIL |
| 14-3 | FRU_CHECK：自动读取并校验 FRU0(CPU)/FRU1(FPGA)：必填字段 Chassis Part Number、Board Mfg Date、Board Mfg、Board Product、Product Manufacturer、Product Name、Product Version | 必填字段齐全且非空；可选字段存在须非空 | 两个 FRU 必填字段全部齐全非空为 PASS；任一缺失或为空为 FAIL |
| 15-2 | BMC_CPU_CHECK：自动执行 `cat /proc/cpuinfo` | model name、BogoMIPS（>0）、Hardware | 三字段齐全有效为 PASS；任一缺失/无效为 FAIL |
| 15-3 | BMC_MEM_CHECK：自动执行 `cat /proc/meminfo` | MemTotal 存在且 > 0 | MemTotal 有效为 PASS；缺失或为 0 为 FAIL |
| 15-4 | RTC_CHECK_Mega：自动读取 OS 时间，与测试机真实时间对比 | 时间差秒数 | 差异 < 60s（`os_time_diff_max` 可配）为 PASS；≥60s 为 FAIL |
| 15-5 | CPU_CHECK：自动执行 `dmidecode -t processor` | Version、Current Speed、Core Count（≥1）、Thread Count（≥1） | 四字段齐全有效为 PASS；任一缺失/无效为 FAIL |
| 15-6 | MEMORY_CHECK：自动执行 `dmidecode -t memory` | 已安装内存 ≥2 条；各条 Manufacturer/Part Number 一致且非空；Maximum Capacity 存在 | 全部满足为 PASS；少于 2 条、规格不一致或字段缺失为 FAIL |
| 15-7 | SENSOR_TEMP_CHECK：自动执行 `ipmitool alioem getsensorvalue` 与 `ipmitool sdr \| grep Temp` | 温度范围：CPU/CPU margin 10~83℃，Inlet <60℃，Outlet <65℃，Memory 10~75℃；功耗/电压仅需数值有效 | 两条命令成功且所有温度在范围内为 PASS；超范围或传感器段缺失为 FAIL |
| 15-8 | FPGA_Chip_ID_Check：自动在 DUT 执行 `moc_i2c_st.sh r 0 244`、`r 0 240` 读取 FPGA Chip ID（高/低 32 位，取 val= 后 hex 数据） | 两条命令成功且输出含有效 hex 数据 | 均成功且数据有效为 PASS；任一失败或无有效数据为 FAIL |
| 15-9 | READ_WRITE_EEPROM_Mega：自动执行 `ipmitool raw 6 0x52 0x9 0xa6 2 0 0` 读取 Mega 卡 FRU（EEPROM）信息 | 返回码 0 且 stdout 非空 | 有返回值为 PASS；执行失败或无返回为 FAIL |
| 16-1 | SCAN_PCI_DEVICE_Mega_OS：自动执行 `lspci -vv` 解析各 PCI 设备链路信息（LnkCap/LnkSta） | LnkSta = Speed 8GT/s, Width x8 的设备数 ≥2 | ≥2 个 x8 设备为 PASS；不足为 FAIL（排查 PCIe 插槽/链路协商） |
| 17-2 | IPERF_TEST_Mega_switch_port：自动在测试机启动 iperf3 服务端（端口 5201，默认 `D:\iperf3.20\iperf3.exe`），SSH 到 OS 执行 `iperf3 -c <server_ip> -t 10 -i 2` | 网络连通；解析出的带宽值 | 带宽 ≥900 Mbit/s（`iperf_min_mbps` 可配）为 PASS；<900、连接失败或 DUT 未装 iperf3 为 FAIL；测试前确认 DUT 网口连接交换机 |
| 18-1 | USB3_0_TEST：自动查找 SanDisk Extreme USB3.0 设备，执行 fio 随机读/随机写（4k、iodepth 32、各 10s） | 设备已识别；读/写 IOPS | 随机读 IOPS >900 且随机写 IOPS >15 为 PASS；任一不达标或设备未找到为 FAIL |
| 19-1 | BMC_DMESG_CHECK：自动执行 `dmesg`（BMC），按黑名单（默认 error/failed/critical/panic 等，`dmesg_blacklist` 可配）检查 | 无黑名单关键词命中 | 无命中为 PASS；命中为 FAIL |
| 19-2 | BMC_MESSAGE_CHECK：自动 `cat /var/log/messages`（BMC），按黑名单（`message_blacklist` 可配）检查 | 无黑名单关键词命中 | 无命中为 PASS；命中为 FAIL |
| 19-3 | BMC_SEL_INFO_CHECK：自动 `ipmitool sel elist`（BMC），黑名单检查并忽略白名单事件（BMC_Boot_Up、Drive Present 等，`sel_whitelist` 可配） | 除白名单事件外无黑名单字符 | 无命中为 PASS；命中为 FAIL |
| 19-5 | OS_DMESG_CHECK：自动执行 `dmesg`（OS），按黑名单（`dmesg_blacklist`）检查 | 无黑名单关键词命中 | 无命中为 PASS；命中为 FAIL |
| 19-6 | OS_MESSAGE_CHECK：自动 `tail -500 /var/log/messages`（OS），黑名单检查并忽略内核正常日志白名单 | 非白名单行无黑名单词 | 无命中为 PASS；命中为 FAIL |
| 19-7 | OS_SEL_INFO_CHECK：自动 `ipmitool sel elist`（OS），黑名单检查并忽略白名单事件 | 除白名单事件外无黑名单字符 | 无命中为 PASS；命中为 FAIL |
| 20-1 | LINUX_EXEC_DMESG_CLEAR：自动执行 `dmesg -C` 清除 OS 内核环形缓冲日志 | 返回码 0 且无 stderr | 执行成功为 PASS；失败为 FAIL |
| 20-2 | LINUX_EXEC_SEL_CLEAR：自动执行 `ipmitool sel clear` 清除 SEL 事件日志 | 返回码 0 且无 stderr | 执行成功为 PASS；备注：清除后 Entries 可能仍为 1（Log area reset/cleared），属 BMC log 机制正常现象 |
| 21-1 | CHECK_SSD_Power_On_Hours：自动枚举 ATA 设备并读取 Power_On_Hours（最终检查） | 所有设备 POH ≤800（`os_ssd_poh_max` 可配） | 全部 ≤800 为 PASS；任一超限、未找到设备或解析失败为 FAIL |

---

## 三、执行方式与结果确认

1. 执行入口：控制机运行 `run_test.py`（选择 MOC2.0 FCT；formal 模式先扫码绑定 SN），或 CLI：`py -3.9 run_test.py --suite v2.0`。
2. 人工确认：11-1/11-2 命令成功后弹出确认框（标题分别为"Tester确认MOC卡健康指数灯为红灯"/"Tester确认MOC卡健康指数灯为绿灯"），操作员目检后点击 YES（PASS）或 NO（FAIL）；弹窗无限等待，必须确认后才执行下一步；命令本身失败时不弹窗、直接 FAIL。
3. 结果查看：本轮结果输出在 `logs/MOC2_0_runs/<SN_时间戳>/test_report.html`（根目录 `logs/test_report.html` 为最新副本），用例日志含各步骤 PASS/FAIL 与失败原因。
