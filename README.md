# SMS-kunlun-MOC-TestPlatform

> **MOC 服务器硬件自动化测试平台** — FCT 单功能用例 + Kingkong(KK) 整机压测双链路，SSH 长连接统一驱动 BMC / OS / PC，一键产出 HTML 测试报告与物料记录。

![Python](https://img.shields.io/badge/Python-3.9-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux-4B5563)
![DUT](https://img.shields.io/badge/DUT-MOC%201.5%20%2F%20MOC%202.0-0EA5E9)
![License](https://img.shields.io/badge/License-Internal%20Use%20Only-9CA3AF)

---

## 目录

- [项目简介](#项目简介)
- [功能特性](#功能特性)
- [系统架构](#系统架构)
- [目录结构](#目录结构)
- [环境要求](#环境要求)
- [安装与配置](#安装与配置)
- [快速开始](#快速开始)
- [使用指南](#使用指南)
- [测试报告](#测试报告)
- [常见问题](#常见问题)
- [安全说明](#安全说明)
- [文档索引](#文档索引)

---

## 项目简介

**kunlun** 是面向 MOC 系列服务器板的整机自动化测试平台，覆盖测试前环境预检、FCT 单功能验证、KK 整机压测、结果上报与物料归档全流程。

平台通过 SSH 长连接同时管理 **BMC / DUT OS / 治具 PC** 三类设备，支持 MOC 1.5 与 MOC 2.0 两条产品线按 Suite 切换用例集与环境配置。

| 产品线 | 硬件平台 | 状态 | 用例规模 |
|---|---|---|---|
| MOC 1.5 | J43 / Inspur / Intel Atom C3958 | 已验证 | 19 项 FCT + KK 全量 |
| MOC 2.0 | J44.34 / Huaqin / Xeon D-1533N | 已验证 | 33 项 FCT + KK 全量 |

---

## 功能特性

| 特性 | 说明 |
|---|---|
| 双链路执行 | `--mode fct` 跑单功能用例，`--mode kk` 下发 Kingkong 压测，`--mode both` 先 FCT 后 KK |
| Suite 切换 | `--suite v1.5` / `v2.0`，自动联动 env 配置、testplan 与用例目录 |
| SSH 长连接 | 按 `(host, port, user)` 缓存 paramiko 会话，测试全程复用，断线自动重建 |
| 用例隔离 | 每用例独立子进程，`join(timeout) + terminate()` 超时强杀，互不污染 |
| HTML 报告 | FCT 生成 `test_report.html` + JUnit XML；KK 生成 `KKtest_report.html`（按测试步骤顺序输出） |
| SN 扫码绑定 | formal 模式测试前扫 SN，运行时注入 FRU 字段 `MOCcard_SN`，日志目录带 SN 前缀 |
| 物料记录 | 测试完成生成 `material_<SN>_<时间戳>.json` + `material_log.csv` 追加台账 |
| 环境预检 | `tool/env_checker.py` 自动检查 DUT 依赖工具、内核模块、I2C 总线 |
| 多 DUT 并行 | `run_multi.py` 按工位池调度，内置 Flask + SocketIO 监控面板 |
| 离线打包 | `build_pkg.py` 编译 pyc 打包 zip，可部署到无 Python 环境的测试主机 |

---

## 系统架构

```mermaid
flowchart LR
    subgraph Host["测试主机 (Windows / Linux, Python 3.9)"]
        A[run_test.py<br/>统一调度] --> B[TestRunner.py<br/>FCT 执行器]
        A --> C[KK 调度模块]
        B --> D[tool/session_manager.py<br/>SSH 会话池]
        C --> D
        B --> E[util/html_report.py<br/>报告生成]
        C --> E
        A --> F[tool/sn_binder.py<br/>SN 绑定 / FRU 注入]
        F --> G[tool/material_gen.py<br/>物料记录]
    end

    subgraph DUT["被测设备"]
        H[BMC<br/>ipmitool / SOL]
        I[DUT OS<br/>CentOS 7.8 / AnolisOS]
        J[FPGA / CPLD / I2C 器件]
    end

    D -->|SSH / SFTP| H
    D -->|SSH / SFTP| I
    D -->|i2c-tools / 串口| J

    E --> R1["logs/MOC*_runs/&lt;SN&gt;_&lt;时间戳&gt;/<br/>test_report.html"]
    E --> R2["logs/MOC*_kk_run/&lt;SN&gt;_&lt;时间戳&gt;/<br/>KKtest_report.html"]
```

**执行链路说明**

1. `run_test.py` 解析 `--mode / --suite / --test-mode / --kk-version`，初始化配置与环境；
2. formal 模式先扫码绑定 SN 并注入 FRU，再进入测试；
3. FCT 链路交给 `TestRunner.py` 按 testplan 顺序/分组执行；
4. KK 链路检查 DUT 上的 KK 包、清理残留进程与日志、启动压测并轮询结果；
5. 结果写入轮次目录，生成 HTML 报告，归档物料记录。

---

## 目录结构

```text
kunlun/
├── run_test.py                  # 主入口: --mode kk|fct|both|deploy / --suite / --dry-run
├── TestRunner.py                # FCT 执行器: 解析 testplan, 分组执行, 生成报告
├── run_multi.py                 # 多 DUT 并行调度 + 监控面板
├── build_pkg.py                 # pyc 离线打包(含冒烟测试)
├── dac_verify.py                # DAC 铜缆批量验证(部署到 DUT 执行)
├── fix_j43_env.py               # DUT 环境修复(CMCI 风暴 / messages 轮转)
├── requirements.txt
│
├── config/                      # 配置中心
│   ├── env/dev.yaml             #   MOC 2.0 设备环境(BMC/OS/PC + baseline)
│   ├── env/j43.yaml             #   MOC 1.5 设备环境
│   ├── suites/{v1.5,v2.0}.yaml  #   Suite 定义(联动 env/testplan/用例目录)
│   ├── test_plan_v1.5.yaml      #   MOC 1.5 测试计划(19 项)
│   ├── test_plan_v2.0.yaml      #   MOC 2.0 测试计划(33 项)
│   ├── dut_pool.yaml            #   多 DUT 工位池
│   ├── sn_bind.yaml             #   SN 绑定 / FRU 注入 / 物料开关
│   ├── kk_test.yaml             #   KK 版本、路径、轮询参数
│   ├── settings.py              #   配置加载器(${ENV} 展开 + 必填校验)
│   └── result.py                #   结果枚举
│
├── MOC1_5_FCT/                  # MOC 1.5 用例集(启用 19 项)
├── MOC2_0_FCT/                  # MOC 2.0 用例集(启用 33 项)
├── testcase/                    # 通用用例(dmesg 检查等)
│
├── tool/                        # 平台工具层
│   ├── session_manager.py       #   SSH 长连接池
│   ├── ssh_runner.py            #   SSH 执行器(命令 / SFTP)
│   ├── local_runner.py          #   本地 subprocess 执行器
│   ├── env_checker.py           #   DUT 环境预检
│   ├── i2c_utils.py             #   I2C 读写(iSMT / SMBus 自适应)
│   ├── sn_binder.py             #   SN 校验 / 绑定 / 结果回填
│   ├── material_gen.py          #   物料记录生成
│   └── blacklist_check.py       #   日志黑名单检查
│
├── util/                        # 报告与公共函数(banner / report / html_report)
├── Log/logger.py                # 日志模块(每用例独立文件 + main.log)
├── tools_rpms/                  # DUT 侧离线依赖(fio / iperf3 / i2c-tools / fct-env)
├── docs/                        # 现场作业 SOP 与截图
├── 各类说明文档/                # 打包部署 / KK 搭建 / 修复记录等专题文档
├── MOC资料文档/                 # FCT 维修操作手册(不入库, 走 Release 附件)
├── 20261029交付TX/              # 客户交付包(不上传)
│
├── logs/                        # 运行时报告(不入库, 按版本分目录)
└── data/                        # SN 绑定与物料记录(不入库, 含产线真实 SN)
```

---

## 环境要求

| 角色 | 系统 | Python | 说明 |
|---|---|---|---|
| 测试主机(平台) | Windows 10+ / Linux | 3.9+ | 运行 `run_test.py`，需能 SSH 到 BMC 与 DUT |
| DUT | CentOS 7.8 / AnolisOS 8.6 | 2.7(系统自带) | 仅执行被下发的简单查询脚本 |
| 依赖库 | — | — | `pyyaml`、`paramiko`；多 DUT 面板额外需 `flask`、`flask-socketio` |

DUT 侧工具由 `tools_rpms/` 提供离线 RPM（fio、iperf3、i2c-tools、ipmitool 等），无需外网。

---

## 安装与配置

### 1. 获取代码

```bash
git clone git@github.com:ckwdawang/SMS-kunlun-MOC-TestPlatform.git kunlun
cd kunlun
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置设备连接（必做）

> 出于安全考虑，仓库内所有密码字段均为空字符串 `pass: ""`，克隆后必须按现场实际填写，否则用例会因认证失败返回 ERROR。

编辑 `config/env/dev.yaml`（MOC 2.0）或 `config/env/j43.yaml`（MOC 1.5）：

```yaml
devices:
  bmc:
    host: "192.168.70.12"
    user: "root"
    pass: "现场填写"            # 或写成 ${BMC_PASS}
  os:
    host: "192.168.70.110"
    user: "root"
    pass: "现场填写"            # 或写成 ${OS_PASS}
```

配置支持 `${VAR}` 环境变量展开，推荐把密码放到环境变量里，避免明文落盘：

```bash
export BMC_PASS='******'
export OS_PASS='******'
# Windows: setx BMC_PASS "******"
```

其他需要按现场调整的字段：

| 文件 | 字段 | 说明 |
|---|---|---|
| `config/env/*.yaml` | `baseline.*` | 期望 IP、性能门限、温度上限、SSD POH 上限等判定基线 |
| `config/env/*.yaml` | `global_tools.*` | ipmitool / eeupdate64e / i2c 等工具路径 |
| `config/dut_pool.yaml` | `duts.*` | 多工位并行时每个 DUT 的 IP / 账号 / 版本 |
| `config/kk_test.yaml` | `kk_version`、`kk_remote_dir` | KK 包版本与 DUT 上的部署路径 |
| `config/sn_bind.yaml` | `default_mode` | `formal`(默认, 必须扫码) / `debug`(跳过绑定) |

### 4. 自检

```bash
python run_test.py --mode fct --dry-run   # 不连真机的链路自检
```

---

## 快速开始

```bash
# 交互菜单(推荐首次使用)
python run_test.py

# MOC 2.0 FCT
python run_test.py --mode fct --suite v2.0

# MOC 1.5 FCT
python run_test.py --mode fct --suite v1.5

# MOC 2.0 KK 压测
python run_test.py --mode kk

# MOC 1.5 KK 压测
python run_test.py --mode kk --kk-version moc15

# 先 FCT, 完成后询问是否继续 KK
python run_test.py --mode both

# 调试模式(跳过扫码绑定, 仍生成物料, SN 记为 DEBUG)
python run_test.py --mode fct --suite v2.0 --test-mode debug
```

> `run_test.py` 没有 `--help` 参数，直接运行进入交互菜单，按 `0` 退出。

---

## 使用指南

### FCT 链路

```bash
python TestRunner.py --suite v2.0
python TestRunner.py --suite v1.5 --env-file config/env/j43.yaml   # 临时覆盖环境配置
```

- 用例启停：`config/test_plan_v1.5.yaml` / `config/test_plan_v2.0.yaml` 中每条用例的 `enable` 字段；
- `fail_continue: true` 表示单项 FAIL 后继续执行后续用例，不中断整轮；
- 每条用例统一签名 `run_test(ssh, config) -> (Result, msg)`。

### KK 链路

1. 检查 DUT 是否已部署 KK 包（未部署且配置了本地包目录时可自动上传）；
2. 清理残留 KK 进程与 `kklog`；
3. MOC 1.5 额外做 CMCI 风暴修复（`dmesg -C` + `/var/log/messages` 轮转 + `ipmitool sel clear`）；
4. 启动 KK 并轮询（默认 60s 一次，最长 48h）；
5. 拉取 `kklog` 到本地轮次目录，解析 `TestReport.yaml` 生成 HTML 报告。

### SN 扫码绑定与物料

- 扫码枪为**键盘模拟型**，USB 即插即用，扫描后自动回车；
- 绑定产物：`data/sn_bind/sn_bind.csv`（总表）+ `binding_<SN>.yaml`（单板详情，测试后回填结果）；
- 复测策略：`retest_policy: allow` 允许同一 SN 复测并新增记录，`block` 则阻断；
- 物料产物：`data/material/material_<SN>_<时间戳>.json` + `material_log.csv`。

### 多 DUT 并行

```bash
python run_multi.py --mode fct --suite v2.0              # 按 dut_pool.yaml 并行跑
python run_multi.py --monitor-only --monitor-port 8080   # 仅启监控面板
python run_multi.py --status                             # 查看工位状态
```

### 离线打包部署

```bash
python build_pkg.py --src . --out dist/kunlun_linux.zip            # 编译 pyc + 冒烟测试
python build_pkg.py --src . --out dist/kunlun_linux.zip --no-smoke
```

目标机解压后执行 `$HOME/miniconda3/bin/python run_test.pyc` 即可，详见 `各类说明文档/PACKAGE_DEPLOY_SPEC.md`。

---

## 测试报告

| 报告 | 路径 | 内容 |
|---|---|---|
| FCT HTML | `logs/MOC*_runs/<SN>_<时间戳>/test_report.html` | 用例名、结果、耗时、ErrorMessage、日志片段 |
| FCT JUnit | 同目录 `test_report.xml` | CI 可解析的标准 JUnit 格式 |
| KK HTML | `logs/MOC*_kk_run/<SN>_<时间戳>/KKtest_report.html` | 按 KK 测试步骤顺序输出各步骤结果，便于定位失败环节 |
| 物料台账 | `data/material/material_log.csv` | SN、结果、轮次目录、时间戳 |

---

## 常见问题

**Q1：克隆后直接跑，用例全部 ERROR？**
仓库内密码为空，先按「安装与配置 → 第 3 步」填写 `config/env/*.yaml` 的 `pass` 字段。

**Q2：`--suite` 切换后连错机器？**
Suite 会联动 env 文件：`v1.5 → env/j43.yaml`、`v2.0 → env/dev.yaml`，检查 `config/suites/*.yaml` 中的 `env` 字段。

**Q3：formal 模式卡在“请扫码”？**
扫码枪需为键盘模拟模式且终端处于焦点；无扫码枪时可临时用 `--test-mode debug`，或手动键入 SN 后回车。

**Q4：KK 长时间无输出？**
轮询默认 60s 一次、最长 48h（`config/kk_test.yaml`）。先用 `--dry-run` 验证本地链路，再检查 DUT 上的 `kkout` 与残留进程。

**Q5：MOC 1.5 的 FPGA i2c 检查失败？**
平台会优先加载 `i2c-dev / i2c_i801 / i2c_ismt` 并动态识别 iSMT 总线（兼容 `7ffe133000`），如总线号偏移需在该用例中确认实际 adapter。

**Q6：HTML 报告中文乱码？**
用 Chrome / Edge 打开；终端查看日志请确认编码为 UTF-8。

---

## 安全说明

- 仓库内**不含任何真实密码**：`config/env/*.yaml`、`config/dut_pool.yaml` 的 `pass` 字段统一为空；`fix_j43_env.py`、`MOC2_0_FCT/test_demo2.py` 中的口令改为从环境变量读取（`DUT_PASS` / `DUT_PASS`）；
- `logs/`（含真实测试日志与截图）与 `data/`（含产线真实 SN）已加入 `.gitignore`，不入库；
- 提交前请用 `git diff` 复核，避免把密码写回配置文件再提交。

---

## 文档索引

| 文档 | 内容 |
|---|---|
| `AGENTS.md` | 项目全局约束：修改流程（先方案 → 报告 → 批准 → 改代码）、限制项 |
| `CLAUDE.md` | 工程架构与知识沉淀（架构 / 机制 / 踩坑清单，新人首选） |
| `handover.md` | 历史进度、已知问题与待办交接 |
| `Multi_DUT_测试手册.md` | 多 DUT 并行调度与监控面板 |
| `MOC2.0测试步骤及操作.md` | MOC 2.0 现场操作步骤 |
| `MOC1.5_FCT_测试用例分析.md` / `MOC2.0_FCT_测试用例分析.md` | 逐用例判定逻辑与失败分析 |
| `MOC测试平台维修逻辑与故障分析.md` | 平台层故障定位 |
| `docs/MOC1.5_MOC2.0_现场测试SOP_v1.0.md` | 现场测试 SOP（FCT + KK 全流程） |
| `各类说明文档/PACKAGE_DEPLOY_SPEC.md` | 离线打包与目标机部署 |
| `各类说明文档/KK_TEST_SET.md` | Kingkong 框架搭建与联调 |
| [Releases](../../releases) 附件 | MOC1.5 / MOC2.0 FCT 维修操作手册、手册模板、FCT 计划标记表、厂商技术手册、金刚培训资料（二进制文档不入库，统一随 Release 发布） |

---

## 贡献约定

1. 从 `main` 拉特性分支：`git checkout -b feature/xxx`；
2. 只做增量修改，**不得删除或改动已有用例的 PASS/FAIL 输出**；
3. 用例文件命名 `UPPER_SNAKE_CASE.py`，必须实现 `run_test(ssh, config)`；
4. 新增 DUT 依赖的 RPM 放入 `tools_rpms/`；
5. 配置结构变更需同步更新 `CLAUDE.md` 与本 README。

---

## 许可证

内部使用，未经授权不得外传或商用。

<p align="center"><i>SMS-kunlun-MOC-TestPlatform · 让整机测试更简单</i></p>
