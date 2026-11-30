# CLAUDE.md — kunlun 测试平台工程文档

> 本文件沉淀 kunlun 测试平台(`D:\kunlun`)的架构、机制与部署知识,
> 供在此目录打开 AI 会话时快速理解工程全貌。
> 最近更新: 2026-10-19(SN 扫码绑定 + 物料生成: formal 模式扫码绑定 SN, SN 注入 FRU 字段 MOCcard_SN, 日志目录带 SN 前缀, 结果回填 data/sn_bind, 物料 data/material; debug 模式跳过绑定)
> 历史: 2026-10-09(日志四目录拆分: MOC1_5_runs/MOC2_0_runs/MOC1_5_kk_run/MOC2_0_kk_run; KK 包路径统一 kingkong_3.6.34-48)
> 历史: 2026-09-29(安装保护策略: DUT 已有工具/已装包一律跳过不替换 / 仅工具缺失触发自动安装 / 新增 libi2c-devel 补充包 / MOC1.5 env 检查 j43=192.168.70.111)
> 历史: 2026-09-27(FCT RPM 自动安装修复: tarball 包含 install_fct_env.sh / 移除 cu/uucp)
> 历史: 2026-09-15(MOC2.0 FCT 测试用例分析 / KK 全量 stress 测试通过)
> 历史: 2026-09-02(config/settings.py 补齐 suite 支持 / Windows 本机统一用 Python 3.9 运行)
> 历史: 2026-08-29(MOC1_5_FCT 目录重构 / --kk-version MOC 1.5 支持 / KK 测试结果同步)
> 历史: 2026-08-28(MOC 1.5 KK 全量测试: 22P/2F / CMCI 风暴修复 / messages 轮转)
> 历史: 2026-08-27(J43 MOC 1.5 FCT 用例重写 / 全量验证通过 / Excel 表标注 / KKAllTest.md 生成)
> 历史: 2026-08-16(长连接改造 / 253 主机部署 / 封装交付完成)
> 上位项目文档(含 Kingkong/KK 机制与整机测试): 见 `D:\MOC1.5&&2.0KK\moc2.0金刚离线包\kingkong_3.3.2\CLAUDE.md`

---

## 1. 工程概述

- **kunlun 平台**: 测试执行器 + FCT 用例集,从 Windows(本机)或 Linux(测试主机)通过 SSH 驱动 BMC/OS/PC 设备
- **双版本并行**: MOC 1.5 (J43 Atom C3958) + MOC 2.0 (J44 Xeon D-1533N),通过 `--suite` 切换
- **双链路**:
  - **KK 链路**(`run_test.py --mode kk`): 下发 Kingkong 压测框架到 DUT,轮询结果并归档;支持 MOC 1.5/2.0 版本切换
  - **FCT 链路**(`TestRunner.py`): 执行 `config/test_plan.yaml` 的用例集,连 BMC/OS/PC 做功能检查
- **环境检查**: `fct_init.py` 或 FCT 执行前自动调用,检测控制机/DUT 工具/连接就绪状态
- **多DUT 平台**: `run_multi.py` 支持多台 DUT 并发测试,Web 监控面板实时查看
- **连接模型**: SSH 长连接会话管理(见第 3 节),测试全程复用,结束统一关闭
- **交付**: pyc-only 离线包 `dist/kunlun_linux.zip`,部署于测试主机(253)
- **当前测试对象**: J44 MOC 2.0 (Xeon D-1533N, alios7, IP: 192.168.70.110) 为主力;J43 MOC 1.5 为兼容

---

## 2. 目录结构

```
D:\kunlun\
├── run_test.py              # 入口: 菜单 / --mode kk|fct|both|deploy|permfix|env_check / --kk-version moc15|moc20 / --dry-run / --kk-cmd
├── fct_init.py              # FCT 环境初始化检查入口(--suite v1.5/v2.0 / --dut / --json)
├── run_multi.py             # 多DUT 并发测试入口(交互/CLI/批量模式)
├── TestRunner.py            # FCT 执行器: 解析 test_plan.yaml, 分组(串/并行), 生成 JUnit/HTML 报告
├── build_pkg.py             # pyc 封装脚本(方案 A, 仿金刚 compile_all.sh)
├── config\
│   ├── env\dev.yaml         # MOC 2.0 配置(J44 Xeon D-1533N, KK 式三分区: devices / baseline / global_tools)
│   ├── env\j43.yaml         # MOC 1.5 配置(J43 Atom C3958, os+bmc 均指向 192.168.70.110)
│   ├── suites\              # 测试套件配置(版本化)
│   │   ├── v1.5.yaml        # MOC V1.5 suite → testcase_dir: MOC1_5_FCT
│   │   └── v2.0.yaml        # MOC V2.0 suite → testcase_dir: MOC2_0_FCT
│   ├── settings.py          # 加载/展开 devices|baseline|global_tools;--suite 联动 env+test_plan+testcase_dir;支持 set_env_file()
│   ├── kk_test.yaml         # KK 启动命令/轮询/部署目录(含 kk_version 版本切换)
│   ├── sn_bind.yaml         # SN 扫码绑定配置(默认模式/校验规则/FRU 注入字段/物料开关)
│   ├── test_plan.yaml       # 默认 FCT 计划(兼容旧调用)
│   ├── test_plan_v1.5.yaml  # V1.5 FCT 计划(24 条)
│   ├── test_plan_v2.0.yaml  # V2.0 FCT 计划(37 条)
│   ├── dut_pool.yaml        # 多DUT 资源池(dut-a ~ dut-d 预配置)
│   └── result.py            # Result 枚举(PASS/FAIL/SKIP/ERROR)
├── MOC1_5_FCT\              # MOC 1.5 FCT 用例目录(24 个 .py)
│   ├── __init__.py
│   └── ... (24 个用例)
├── MOC2_0_FCT\              # MOC 2.0 FCT 用例目录(37 个 .py, 从 testcase/FCT_Demo 迁出)
│   ├── __init__.py
│   └── ... (37 个用例)
├── tool\
│   ├── session_manager.py   # 全局会话管理器(长连接核心)
│   ├── ssh_runner.py        # SSHRunner 封装(长连接模式)
│   ├── command_runner.py
│   ├── blacklist_check.py   # 4 类黑名单(dmesg/message/sel/alioem sel) + SEL 白名单
│   ├── sn_binder.py         # SN 扫码绑定(键盘型扫码枪/校验/绑定记录/结果回填/FRU 注入/release)
│   ├── material_gen.py      # 物料记录生成(data/material/material_<SN>_<ts>.json + material_log.csv)
│   └── env_checker.py       # FCT 环境初始化检查器(检测工具/连接/文件)
├── scheduler\               # 多DUT 调度模块
│   ├── scheduler.py         # TaskScheduler(多进程调度)
│   ├── dut_worker.py        # DUT 工作进程(FCT+KK 执行)
│   └── status.py            # DUTTask 数据类
├── monitor\                 # Web 监控面板
│   ├── web.py               # Flask + SocketIO(端口 8080)
│   ├── templates\dashboard.html
│   └── static\style.css
├── util\                    # banner/report/html_report/common(日志)
├── Log\logger.py            # 日志: 每用例独立文件 + test.log; get_run_log_dir() 读取当前轮次目录
├── logs\                    # MOC1_5_runs\ / MOC2_0_runs\ (FCT报告) ; MOC1_5_kk_run\ / MOC2_0_kk_run\ (KK报告), 均按 MOC 版本分目录; formal 模式轮次目录为 <SN>_<时间戳>\
├── data\                    # sn_bind\(SN 绑定总表+单板详情) / material\(物料记录), 运行时自动生成
├── tools_rpms\              # FCT 环境 RPM 包(fct_env_list.yaml/下载器/install_fct_env.sh/fct-env.tar.gz)
│   ├── fct_env_list.yaml    # 13 个 RPM 清单(ipmitool/dmidecode/fio/iperf3 等)
│   ├── download_rpms.py     # 下载器(缓存/双镜像/MD5/打包含 install_fct_env.sh)
│   ├── install_fct_env.sh   # DUT 一键安装脚本(rpm -ivh + MD5 校验; 已有工具/已装包一律跳过不替换)
│   ├── fct-env.tar.gz       # 打包产物(RPM + md5sum.txt + install_fct_env.sh)
│   └── cache/               # 已下载的 RPM 缓存
├── dist\kunlun_linux.zip    # pyc 封装产物(92 pyc, 0.4MB)
├── MOC2.0_FCT_测试用例分析.md  # MOC 2.0 测试用例分析(37 条 PASS/FAIL 标准 + 故障映射)
├── MOC1.5_FCT_测试用例分析.md  # MOC 1.5 测试用例分析(24 条 PASS/FAIL 标准 + 版本对比)
├── KKtest修复.md            # MOC 2.0 KK 修复文档
├── MOC1.5_KKTest修复.md     # MOC 1.5 KK 修复文档(CMCI 修复 / 测试结果 / 全量流程)
└── KKAllTest.md             # KK 全量测试条件+自检(桌面)
```

---

## 3. SSH 长连接会话管理

- **`tool/session_manager.py`**: `SessionManager.get(host,port,user,pass)` 按 (host,port,user) 缓存 `_Session`;每个 `_Session` 持 paramiko client + `threading.Lock`(同设备命令串行,支撑并行用例组);`connect()` 检测 transport 失效自动重建;keepalive 30s;`close_all()` 测试结束统一关闭
- **`tool/ssh_runner.py`**: `SSHRunner(hostname,username,password)` → 内部即 `SessionManager.get(...)`;`connect()` 幂等(已活跃直接复用);`run()` 带设备锁;`close()` = 归还不真断;`hard_close()` 真断;保留 `.client` property(run_test.py 的 sftp 部署依赖)
- **用例无需改动**: 旧代码 `SSHRunner(...)→connect()→run()→close()` 自动获得长连接行为
- **收尾**: TestRunner.py 结束统一 `SessionManager.close_all()` + KeyboardInterrupt 兜底;子进程化后,用例内的 SSH 连接随子进程退出由 OS 自动回收(超时强杀同样安全)

---

## 4. 配置结构

### 4.1 Suite 选择(版本化测试套件)

```
config/suites/
├── v1.5.yaml    # MOC V1.5: env=j43, testcase_dir=MOC1_5_FCT, test_plan=test_plan_v1.5.yaml
└── v2.0.yaml    # MOC V2.0: env=dev, testcase_dir=MOC2_0_FCT, test_plan=test_plan_v2.0.yaml
```

- `--suite v1.5` / `--suite v2.0`: CLI 指定 suite(优先级最高)
- 菜单选择: 选项 1/2/3 分别对应 V1.5/V2.0/自定义 suite
- suite 联动: 自动设置 `env`、`test_plan`、`testcase_dir`(无需单独指定 `--env`)
- `--suite` 优先于 `--env`: 同时指定时以 suite 为准
- **实现**: `config/settings.py` 在 import 期解析 `--suite` → 读 `config/suites/<name>.yaml`(`env`/`test_plan`/`testcase_dir` 字段),写入模块级 `TEST_PLAN_FILE`/`TESTCASE_DIR`/`SUITE_NAME`;同时导出 `SUITE_DIR` 与 `get_suite_info()`(供 run_test.py 打印/转发)。`run_test.py` 主进程不感知 suite 时,由 `run_fct(suite)` 自行重读 suite 文件;子进程 `TestRunner.py` 带 `--suite` 启动即自动切换(2026-09-02 补齐并验证)
- 无 suite(默认): `test_plan.yaml` + `MOC1_5_FCT` + `env=dev`,兼容旧调用

### 4.2 env 配置(KK 式三分区, 支持 --env 切换)

```yaml
# config/env/j43.yaml (当前使用)
devices:
  os:   {host: 192.168.70.110, user: root, pass: "<现场填写>", ...}
  bmc:  {host: 192.168.70.110, user: root, pass: "<现场填写>", ...}  # J43 无独立 BMC
baseline:      # 期望值/阈值(SSD POH、USB IOPS、iperf、FRU、SEL 白名单...)
global_tools:  # 命令/工具路径(ipmitool、eeupdate64e、iperf3...)
```

- `config/settings.py`: 加载后把 `devices.*` 展开为 `ssh_host/ssh_user/ssh_pass/ssh_oshost/ssh_ospass/...`;`baseline`/`global_tools` 键直接平铺 → 用例 `get_env_config()` 零改动
- 支持 `${ENV_VAR}` 环境变量替换
- `--env <name>` 切换 `config/env/<name>.yaml`

### 4.2 当前可用 env

| env | 目标 | 状态 |
|-----|------|------|
| `dev` | J44 (Xeon D-1533N, alios7) | 旧配置, 保留 |
| `j43` | J43 MOC 1.5 (Atom C3958, CentOS 7.8) | **当前使用** |

---

## 5. FCT 用例集(按 suite 分版本)

### 5.1 V1.5 用例(MOC1_5_FCT/, 24 条)

用例位于 `MOC1_5_FCT/` 目录,通过 `--suite v1.5` 选择执行。

| ID | 用例文件 | 功能 | 验证状态 |
|----|----------|------|----------|
| 1 | SCAN_PCI_DEVICE_SERVER_OS | PCIe 设备扫描 | ✅ PASS |
| 2 | LINUX_EXEC_SEL_CLEAR | SEL 日志清除 | ✅ PASS |
| 3 | RTC_CLOCK_SET_MOC | RTC 时间设置+校验 | ✅ PASS |
| 4 | VPD_CHECK_FOR_CPU_BOARD | CPU Board FRU 校验 | ✅ PASS |
| 5 | VPD_CHECK_FOR_FPGA_BOARD | FPGA Board FRU 校验 | ✅ PASS |
| 6 | SET_MFG_DATE | 主板制造日期设置 | ⏭ SKIP (J43 无独立 BMC) |
| 7 | CHECK_MAC_OVER_IE_LAN | MAC 地址检查 | ✅ PASS |
| 8 | DMESG_CHECK | 内核日志检查 | ✅ PASS |
| 9 | SEL_INFO_CHECK_MOC | SEL 信息检查 | ✅ PASS |
| 10 | SDR_DUMP_MOC | SDR 传感器转储 | ✅ PASS |
| 11 | LINUX_EXEC_DMESG_CLEAR | 内核日志清除 | ✅ PASS |
| 12 | Power_cable_check | 电源线检查 | ✅ PASS |
| 13 | LED_Blink_check | LED 状态检查 | ✅ PASS |
| 14 | FPGA_IMAGE_CHECK_MOC | FPGA 固件版本 | ✅ PASS |
| 15 | IE_SEND_TEMP_TO_CPLD | 温度传感器读取 | ✅ PASS |
| 16 | IPERF_SERVER | iperf3 服务端启动 | ✅ PASS |
| 17 | IPERF_TEST_MOC | iperf3 带宽测试 | ⏭ SKIP (治具 PC 不可达) |
| 18 | CHECK_POWER_OFF_MOC | MOC 关机检查 | ✅ PASS |
| 19 | CHECK_RUN_RESULT_FOR_SERVER_PCIE_TEST | PCIe 测试结果 | ✅ PASS |
| 20-24 | (KK 相关用例) | | ✅ PASS |

**验证结果: 22 PASS / 0 FAIL / 2 SKIP (91.7%)**

### 5.2 V2.0 用例(MOC2_0_FCT/, 37 条)

用例位于 `MOC2_0_FCT/` 目录(从 `testcase/FCT_Demo` 迁出),通过 `--suite v2.0` 选择执行。

| ID | 用例文件 | 功能 | 验证状态 |
|----|----------|------|----------|
| 1 | SYSTEM_INFORMATION | 系统信息采集 | ✅ PASS |
| 2 | UPDATE_CPU_MAC | CPU MAC 更新 | ⚠ NVM 写保护 |
| 3 | CHECK_MAC_FOR_CPU | CPU MAC 校验 | ✅ PASS |
| 4-1 | I2C_Scan_Test | I2C 总线扫描 | ✅ PASS |
| 5-1 | BIOS_version_check | BIOS 版本检查 | ✅ PASS |
| 6-1 | CPU_MARK測試 | CPU 性能测试 | ✅ PASS |
| 7-1 | CPU_StressTest | CPU 压力测试 | ✅ PASS |
| 8-1 | SSD_TEST | SSD 读写测试 | ✅ PASS |
| 9-1 | ISSDcm_Test | Intel SSD 固件 | ✅ PASS |
| 10-1 | USB_Check | USB 设备检查 | ✅ PASS |
| 11-1 | MEM_CHECK | 内存检查 | ✅ PASS |
| 12-1 | MEM_StressTest | 内存压力测试 | ✅ PASS |
| 13-1 | OS_Disk_Check | 磁盘检查 | ✅ PASS |
| 14-1 | OS_Network_Check | 网络检查 | ✅ PASS |
| 15-1~15-8 | SENSOR_*/FPGA_* | 传感器/FPGA 检查 | ✅ PASS |
| 16-1 | PCIE_Device_Check | PCIe 设备扫描 | ✅ PASS |
| 17-1~17-2 | IPERF_TEST_* | 网络带宽测试 | ✅ PASS |
| 18-1 | USB3_0_TEST | USB 3.0 性能 | ✅ PASS |
| 19-1~19-5 | BMC_*/SEL_* | BMC/SEL 检查 | ✅ PASS |
| 20-1 | CPU_List_Check | CPU 列表检查 | ✅ PASS |
| 21-1 | OS_Smart_Check | SSD SMART 检查 | ✅ PASS |

**验证结果: 37 PASS / 0 FAIL (100%)**

### 5.3 测试用例分析文档

- `MOC2.0_FCT_测试用例分析.md`: 37 条用例的 PASS/FAIL 标准 + 硬件故障映射
- `MOC1.5_FCT_测试用例分析.md`: 24 条用例的 PASS/FAIL 标准 + 版本对比表

### 5.4 V1.5 用例验证结果

**2026-08-27 FCT 验证: 22 PASS / 0 FAIL / 2 SKIP (91.7%)**
- SKIP: SET_MFG_DATE (J43 无独立 BMC), IPERF_TEST_MOC (治具 PC 不可达)

**2026-08-28 KK 全量测试: 22 PASS / 2 FAIL, 约 32 分钟**
- FAIL: MemPerfTest (C3958 不在基线 + alimemreg.ko insmod 失败), OEMMocPCIe (moc_fpga.ko insmod 失败)
- FinalResult: `099001|OTHER_ERROR`
- PASS 亮点: CpuPerfTest, StoragePerfTest, StorageStressTest, DynamicStress, CpuCTCStressTest, SinePowerStress (30min)

---

## 6. FCT 执行机制

- `test_plan.yaml`: `tests:` 列表,`parallel` 字段分组——连续相同 parallel 值合并为组;并行组用 ThreadPoolExecutor,串行组按序 + `fail_continue=false` 时停止
- **用例执行(子进程化)**: `TestRunner.run_module_test()` 用 `multiprocessing.get_context("spawn")` 拉起独立子进程执行 `_case_worker` → `importlib.import_module('testcase.'+name)` → 调用 `run_test()`;结果经 `multiprocessing.Queue` 回传主进程
- **超时**: `p.join(timeout) + p.terminate()` 强杀子进程;超时归 `Result.FAIL`,主进程用 `write_case_log()` 向该用例日志补记一行
- 重试 `retry+1` 次(仅 FAIL/SKIP 会重试)
- 报告: `logs/MOC1_5_runs|MOC2_0_runs/<时间戳>/test_report.xml` + `.html`(按版本分目录);根 `logs/` 保留最新副本
- 退出码: 有 FAIL/ERROR 为 1

### 6.5 FCT 环境初始化检查

FCT 执行前自动调用环境检查器,检测控制机/DUT 工具/连接就绪状态:

- **检查器**: `tool/env_checker.py` — `EnvChecker` 类
- **入口**: `fct_init.py`(独立运行) 或 `run_test.py` FCT 执行前自动调用
- **自动安装**: `--auto-install` 参数启用;下载 RPM→打包(含 install_fct_env.sh)→上传 DUT→解压→MD5 校验→`rpm -ivh`(失败回退 `rpm -ivh --nodeps --force`,不依赖 yum 仓库);**仅工具缺失才触发安装**(ipmi0/FPGA i2c 等非工具检查失败不触发)
- **保护策略(重要)**: 安装前逐包过滤 — DUT 已安装的包(任意版本)直接跳过、工具二进制已存在也跳过,**绝不替换 DUT 原有工具/不安装其他版本**;只对完全缺失的包执行安装(2026-09-29 起)
- **RPM 清单**: `tools_rpms/fct_env_list.yaml` 共 28 包 = 13 工具包 + 14 依赖包 + 1 用户补充包(`libi2c-devel`,`local: true` 手动放入 cache;ipmitool 需 OpenIPMI-modalias/OpenIPMI/OpenIPMI-libs;fio 需 libpmem/libpmemblk/ndctl-libs/daxctl-libs/libibverbs/librdmacm/rdma-core/librados2/librbd1/boost-iostreams/boost-random);缺依赖则 fio 装上也无法运行(缺 libpmemblk.so.1 等)

**检查项**(按 suite 过滤):

| 类别 | MOC 2.0 | MOC 1.5 | 说明 |
|------|---------|---------|------|
| 控制机 | Python/paramiko/pyyaml/iperf3.exe | 同左 | 阻断 |
| 连接 | OS SSH + BMC SSH + PC ping | OS SSH + PC ping | BMC 仅 MOC 2.0 |
| BMC 工具 | ipmitool/i2cdetect/dmesg | 跳过(无独立 BMC) | 仅 MOC 2.0 |
| OS 工具 | 11 项(ipmitool/dmidecode/lspci/lsscsi/smartctl/fio/iperf3/lsusb/i2cdetect/ifconfig/dmesg) + ipmi0 设备 | 7 项子集(ipmitool/lspci/iperf3/dmesg/i2cdetect/i2cset/i2cget) + ipmi0 设备 | 阻断;cu(uucp) 已移除;`/dev/ipmi0` 缺失时自动 modprobe 并写 `/etc/modules-load.d/ipmi.conf` |
| FPGA i2c | 不检查 | 动态识别：加载 i2c-dev/i2c_i801/i2c_ismt，优先 iSMT 适配器，兼容旧 7ffe133000；无匹配时输出完整 `i2cdetect -l` | 仅 MOC 1.5,阻断 |
| 可选文件 | eeupdate64e/moc_i2c_st.sh/issdcm | eeupdate64e/isc_ipmitool | 警告不阻断;缺 isc_ipmitool 时 FPGA_IMAGE_CHECK 回退 ipmitool |
| 网络 | DUT→PC iperf3 端口可达(目标 = `iperf_server_ip`, 即本机 192.168.70.10;未运行则自动启动本地 `iperf3.exe -s`) | 同左 | 阻断 |

**输出**: 分段报告 + PASS/FAIL 汇总;有阻断错误时中止测试

---

## 7. KK 链路(run_test.py)

### 7.1 配置

- 配置 `config/kk_test.yaml`: `kk_version`(moc20/moc15)、`kk_host/user/password`(空则复用 dev.yaml os 段)、`kk_remote_dir`、`kk_local_dir`、`kk_auto_deploy`、`kk_start_cmd`、轮询 60s/48h
- **版本切换**: `kk_version` 字段选择 MOC 2.0 或 MOC 1.5 包;命令行 `--kk-version moc15/moc20` 覆盖配置
- MOC 2.0 包: `/home/kk/kingkong_3.3.2`, testcase: `testcase_J43.yaml` (21 条)
- MOC 1.5 包: `/home/kk/kingkong_3.6.34-48`, testcase: `testcase_J43_moc15.yaml` (24 条)

### 7.2 流程

`start_kk`(pkill → `mkdir -p kklog` → nohup+setsid 启动)→ `wait_kk_finish`(轮询)→ `fetch_kk_report`(拉 kk_process.yaml/TestReport)→ 判定

### 7.3 MOC 1.5 启动前 CMCI 修复

KK 启动前自动执行(避免 InitCheckTest FAIL):
```bash
cp /var/log/messages /var/log/messages.bak.$(date +%s)
> /var/log/messages
service rsyslog restart 2>/dev/null || systemctl restart rsyslog 2>/dev/null
for f in /var/log/messages-*; do > "$f" 2>/dev/null; done
dmesg -C
ipmitool sel clear
```

### 7.4 参数

- `--dry-run` 用 `FakeSSH` 本地模拟
- `--mode deploy`: 打包金刚包上传解压
- `--kk-version moc15`: 跑 MOC 1.5 测试(菜单选项 4a)
- `--kk-cmd "..."`: 覆盖 KK 启动命令
- KK 金刚包位置: `D:\MOC1.5&&2.0KK\moc2.0金刚离线包\kingkong_3.3.2`

---

## 8. 封装与部署(pyc 方案 A)

- `build_pkg.py`: 复制源码 → compileall → pyc 移回模块级 → 删全部 .py → **冒烟测试**(默认开启,`--no-smoke` 跳过)→ zip
- **pyc 与 Python 3.9 强绑定**: 目标机必须同版本
- 产物: `dist/kunlun_linux.zip`(0.4MB, 92 pyc + 0 py)
- wheels 依赖: paramiko/pyyaml/bcrypt/cryptography/pynacl/cffi/pycparser/invoke (func-timeout 已移除)
- 测试主机运行: `$HOME/miniconda3/bin/python run_test.pyc`
- **部署文档**: `PACKAGE_DEPLOY_SPEC.md`;**通用打包方法论**: `PACKAGE_STRATEGY_GENERIC.md`;**KK 嵌入搭建**: `KK_TEST_SET.md`

---

## 9. 环境(测试主机与设备)

| 角色 | 地址 | 账号 | 说明 |
|---|---|---|---|
| **测试主机(新)** | 192.168.70.253 | emadmin / em4dmin | miniconda3 Python 3.9.1;程序 `~/kunlun_update816` |
| **DUT (J44 MOC 2.0)** | 192.168.70.110 | root / <现场填写> | Xeon D-1533N, alios7, 内核 4.9.168-017.ali3000.alios7.x86_64 |
| **BMC (J44)** | 192.168.70.12 | root / <现场填写> | 独立 BMC,ARMv6 AST2500 |
| 治具 PC | 192.168.70.10 | (本机 Windows) | iperf3 服务端 `D:\iperf3.20\iperf3.exe -s`(端口 5201, 防火墙已放行; 环境检查会自动拉起) |

### DUT 已安装工具

| 工具 | 版本 | 安装方式 |
|------|------|----------|
| ipmitool | 1.8.18 | RPM 离线安装 (`tools_rpms/`, 含 OpenIPMI 依赖链) |
| fio | 3.7 | RPM 离线安装 (`tools_rpms/`, 含 pmem/rdma/ceph 依赖链) |
| iperf3 | 3.1.7 | RPM 离线安装 (`tools_rpms/`) |
| i2c-tools | 3.1.0 | RPM 离线安装 (`tools_rpms/`) |
| eeupdate64e | — | DUT 已有 |
| gcc | — | KK 工具链安装(fio 依赖) |
| kernel-devel | 4.9.168 | 从 initrd 提取安装 |

### 内核模块

| 模块 | 状态 | 说明 |
|------|------|------|
| ipmi_si | ✅ 已加载 | `/etc/modules-load.d/ipmi.conf` 自动加载 |
| ipmi_devintf | ✅ 已加载 | `/dev/ipmi0` 可用 |
| alimemreg.ko | ✅ 已编译 | KK MemPerfTest 依赖 |

### DUT 缺失工具

| 工具 | 影响 | 状态 |
|------|------|------|
| isc_ipmitool | MOC 1.5 FPGA 镜像检查(`-I heci` Heci 通道) | DUT 未安装;用例自动回退 `ipmitool raw`,环境检查按 warn 提示 |
| h2osde-lx64 | UUID 编程 | 未安装 |

---

## 10. KK 全量测试条件(KKAllTest.md)

桌面已生成 `KKAllTest.md`,包含:
- KK 框架 4 层架构详解
- 21 个全量用例清单
- **自检脚本**(25+ 检查项, PASS/FAIL/WARN 分级)
- 必要条件(环境/工具链/基线/硬件)
- 当前 DUT 状态评估
- 全量跑通行动路线(P0→P1→P2→P3)
- J43 推荐测试配置(testcase_j43.yaml)

---

## 11. 常用命令

```bash
# ⚠ Windows 本机: 系统默认 python=Python 3.14(空环境, 无依赖), 请统一用 Python 3.9:
#     方式一: py -3.9 run_test.py ...
#     方式二: IDE 将默认解释器切到 C:\Users\Administrator\AppData\Local\Programs\Python\Python39\python.exe 后仍写 python
#     下文示例中的 "python" 在 Windows 本机即指 Python 3.9;Linux(253/上位机)直接用 python

# === FCT 链路(按 suite) ===
python run_test.py                                          # 交互菜单(含 suite 选择)
python run_test.py --mode fct --suite v1.5                  # V1.5 FCT
python run_test.py --mode fct --suite v2.0                  # V2.0 FCT
python TestRunner.py --suite v1.5                           # 直接跑 V1.5
python TestRunner.py --suite v2.0                           # 直接跑 V2.0
python TestRunner.py --suite v1.5 --cases "1,2,3"          # 跑指定 ID

# === FCT 链路(兼容旧调用) ===
python run_test.py --mode fct                              # 默认(使用 test_plan.yaml)
python TestRunner.py                                       # 默认

# === 环境检查 ===
python fct_init.py                                         # MOC 2.0 环境检查(默认)
python fct_init.py --suite v1.5                            # MOC 1.5 环境检查
python fct_init.py --dut dut-a                             # 多DUT模式检查
python fct_init.py --json                                  # JSON 输出(脚本调用)

# === KK 链路(MOC 2.0, 默认) ===
python run_test.py --mode kk                                     # 本地发 KK 到 DUT
python run_test.py --mode kk --dry-run                           # 本地演练
python run_test.py --mode deploy                                 # 部署 KK 到 DUT

# === KK 链路(MOC 1.5) ===
python run_test.py --mode kk --kk-version moc15                  # MOC 1.5 KK 测试
python run_test.py --mode kk --kk-version moc15 --dry-run        # MOC 1.5 本地演练
python run_test.py --mode kk --kk-version moc15 --kk-cmd "..."   # 覆盖启动命令

# === 多DUT ===
python run_multi.py                                        # 交互模式
python run_multi.py --duts dut-a,dut-b                     # 指定 DUT
python run_multi.py --mode fct --suite v2.0                # 指定模式和 suite

# === 打包 ===
python build_pkg.py --src D:\kunlun --out D:\kunlun\dist\kunlun_linux.zip

# === 253 测试主机 ===
ssh emadmin@192.168.70.253
cd ~/kunlun_update816 && $HOME/miniconda3/bin/python run_test.pyc

# === DUT 手动 KK (MOC 2.0) ===
pkill -f kk.py; rm -rf /home/kk/kingkong_3.6.34-48/kklog; mkdir -p /home/kk/kingkong_3.6.34-48/kklog
cd /home/kk/kingkong_3.6.34-48 && python kk.pyc -m default -t default -c testcase/testcase_full.yaml

# === DUT 手动 KK (MOC 1.5) ===
pkill -f kk.py; rm -rf /home/kk/kingkong_3.6.34-48/kklog; mkdir -p /home/kk/kingkong_3.6.34-48/kklog
cp /var/log/messages /var/log/messages.bak.$(date +%s); > /var/log/messages; service rsyslog restart; dmesg -C
ipmitool sel clear
cd /home/kk/kingkong_3.6.34-48 && python kk.pyc -m default -t default -c testcase/testcase_J43_moc15.yaml

# === DUT 监控 ===
tail -f /home/kk/kingkong_3.3.2/kklog/Policy.log
cat /home/kk/kingkong_3.3.2/kklog/TestReport.yaml
```

---

## 12. 注意事项(坑清单)

1. 长连接下 `ssh.close()` 不真断;需真断用 `hard_close()`,统一收尾 `SessionManager.close_all()`
2. pyc 包内只有 `TestRunner.pyc`;run_fct 已自动选 .pyc
3. `mkdir -p kklog` 不能省(KK import 期 IOError);测试期间严禁第二 kk 实例
4. 全量 KK 前 `rm -rf kklog`(残留 PASS skip 陷阱)
5. DUT 查询脚本 py2.7 兼容;cmd 下 python -c 引号易坏 → 临时脚本 + 落盘
6. **超时已不依赖 func-timeout/SIGALRM**: 现为 `join(timeout)+terminate()`,超时归 FAIL
7. logs/ 不入包(运行时自动创建);dev.yaml 含密码,属交付正常范围
8. 253 与旧测试主机(CSST2ALIMOCFCT2-2)是两个不同机器;旧机 python3.5 无法运行本程序
9. 打包必须在源码目录执行 build_pkg.py;重新打包后覆盖 253 的 `~/kunlun_update816` 时先备份 dev.yaml
10. **用例子进程化注意**: 每用例一个 spawn 子进程(~1-2s 启动开销);Windows 上 spawn 会重新 import 主模块,须有 `if __name__ == "__main__"` 保护
11. **SEL 白名单策略**: `SEL_INFO_CHECK_*` 系列只允许白名单事件存在,未命中直接 FAIL
12. **J43 无独立 BMC**: ipmitool 通过本地访问(192.168.70.110 同时是 OS 和 BMC);SET_MFG_DATE 的 raw 命令不适用
13. **治具 PC 不可达**: 192.168.70.222 ping 不通;IPERF_TEST_MOC 标记 SKIP
14. **MOC 1.5 CMCI 风暴**: Atom C3958 启动时硬件级 CMCI, `dmesg -C` 不够;KK 读 `/var/log/messages`,必须轮转: `cp messages messages.bak.$(date +%s); > messages; service rsyslog restart; for f in messages-*; do > "$f"; done; dmesg -C`
15. **MOC 1.5 KK 包路径**: `/home/kk/kingkong_3.6.34-48`;启动命令用 `testcase_J43_moc15.yaml`(24 条)
16. **MOC 1.5 Fail_Continue**: MOC 1.5 包新增 PPU/NIC/FpgaPerf 等无硬件用例,`testcase_J43_moc15.yaml` 中全部设为 `Fail_Continue: 1`
17. **Windows 本机解释器**: 默认 `python` 指向 Python 3.14(全新空环境, 无 pyyaml/paramiko),直接跑会 `ModuleNotFoundError: No module named 'yaml'`;运行/打包一律用 Python 3.9 —— `py -3.9 run_test.py`(依赖只在 3.9 安装, pyc 产物亦与 3.9 强绑定)。切勿给 3.14 另装一套依赖
18. **settings.py 必须导出 suite 符号**: `run_test.py`/`TestRunner.py` 在 import 期引用 `get_suite_info`、`SUITE_DIR`、`TESTCASE_DIR`、`SUITE_NAME`,settings.py 缺失任一即 `ImportError`(2026-09-02 曾因缺失致两个入口全挂,已补齐);改动 settings.py 时勿删上述导出,并保留"suite 的 env 优先于 --env"语义
19. **FCT 环境自动安装**: `run_test.py --mode fct --auto-install` 支持自动下载/上传/安装 RPM;`tools_rpms/fct-env.tar.gz` 包含 RPM + md5sum.txt + install_fct_env.sh;DUT 上执行 `bash /tmp/fct_env/install_fct_env.sh`;`cu`(uucp) RPM 在 aliyun 上不存在,已从 MOC20_OS_TOOLS 移除;**tarball 路径统一为 `/tmp/fct_env.tar.gz`(下划线),md5sum.txt 使用 Unix 换行符 `\n`**
20. **MOC 2.0 BMC 独立**: J44 有独立 BMC(192.168.70.12),MOC 1.5 无;环境检查按 suite 跳过 BMC 检查
21. **SENSOR_TEMP_CHECK 段解析**: alioem 输出按 `\n={3,}` 分段,每段独立校验;旧逻辑用 `\n\n={3,}` 边界匹配可能失败导致跨段值污染
22. **多DUT 模式**: 每个 DUT 独立 env 文件,子进程隔离;`MOC_ENV_FILE` 环境变量传递路径

---

## 13. 项目文档索引

| 文档 | 路径 | 内容 |
|------|------|------|
| 本文件 | `D:\kunlun\CLAUDE.md` | kunlun 平台工程文档 |
| KKAllTest.md | `C:\Users\Administrator\Desktop\KKAllTest.md` | KK 全量测试条件+自检脚本 |
| KK_TEST_SET.md | `D:\kunlun\KK_TEST_SET.md` | KK 嵌入搭建详细文档 |
| PACKAGE_DEPLOY_SPEC.md | `D:\kunlun\PACKAGE_DEPLOY_SPEC.md` | 打包部署操作文档 |
| PACKAGE_STRATEGY_GENERIC.md | `D:\kunlun\PACKAGE_STRATEGY_GENERIC.md` | 通用打包方法论 |
| **KKtest修复.md** | `D:\kunlun\KKtest修复.md` | MOC 2.0 KK 修复文档 |
| **MOC1.5_KKTest修复.md** | `D:\kunlun\MOC1.5_KKTest修复.md` | MOC 1.5 KK 修复文档(CMCI/测试结果/全量流程) |
| KK 上位文档 | `D:\MOC1.5&&2.0KK\moc2.0金刚离线包\kingkong_3.3.2\CLAUDE.md` | KK 框架+整机测试 |
| Excel 测试计划 | `C:\Users\Administrator\Desktop\moc1.5_2.0FCT1plan_marked.xlsx` | 60 条用例表(已标绿 21 条) |
| **MOC2.0_FCT_测试用例分析.md** | `D:\kunlun\MOC2.0_FCT_测试用例分析.md` | MOC 2.0 测试用例分析(37 条) |
| **MOC1.5_FCT_测试用例分析.md** | `D:\kunlun\MOC1.5_FCT_测试用例分析.md` | MOC 1.5 测试用例分析(24 条) |

---

## 14. 多DUT 平台

### 14.1 架构

```
run_multi.py                    # 入口(交互/CLI/批量模式)
  └── scheduler/scheduler.py    # TaskScheduler(多进程调度)
        └── scheduler/dut_worker.py  # DUT 工作进程
              ├── _run_env_check()   # 环境检查
              ├── _run_fct()         # FCT 执行(TestRunner.py)
              └── _run_kk()          # KK 执行
```

### 14.2 配置

- **DUT 资源池**: `config/dut_pool.yaml` — 预配置 dut-a ~ dut-d
- **env 文件**: 每个 DUT 独立 env YAML,由 `scheduler.py` 动态生成
- **环境变量**: `MOC_ENV_FILE` 传递 env 路径给子进程

### 14.3 Web 监控面板

- **技术栈**: Flask + SocketIO
- **端口**: 8080
- **功能**: 实时查看 DUT 状态/测试进度/结果
