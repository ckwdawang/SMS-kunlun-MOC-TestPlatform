# KK 嵌入 Test 整体搭建文档

> 面向:在本地(Windows)通过 `run_test.py` 把 Kingkong(KK)3.3.2 嵌入到整机测试执行链路中,
> 实现「发送脚本 → DUT 执行 → 轮询监控 → 结束判定 → 报告回拉 → 本地归档」的完整闭环。

---

## 1. 总体架构

```
┌─────────────────────────────── 本地 (Windows) ───────────────────────────────┐
│  D:\kunlun\                                                                  │
│   ├── run_test.py                 测试执行器(入口)                          │
│   ├── config\kk_test.yaml         KK 运行配置(host/命令/轮询参数)           │
│   ├── config\settings.py          环境配置(get_env_config)                  │
│   ├── config\dev.yaml             ssh_oshost/ssh_osuser/ssh_ospass 兜底来源  │
│   ├── tool\ssh_runner.py          SSH 执行器(detach 模式支持后台命令)        │
│   └── logs\kk_run\<时间戳>\        每轮测试结束自动归档:                     │
│         TestReport.yaml / kkout / kk_process.yaml / logs_list.txt            │
└──────────────┬──────────────────────────────────────────────────────────────┘
               │ SSH (paramiko, root@192.168.70.110:22)
┌──────────────▼─────────────────────────────── DUT (alios7, python 2.7) ──────┐
│  /home/kk/kingkong_3.3.2/                                                    │
│   ├── kk.pyc                        KK 主程序(python kk.pyc -m -t -c 启动)  │
│   ├── testcase\testcase_full.yaml   测试计划(TestPlan)                       │
│   ├── testcase\testcase_smoke.yaml  短用例验证计划(链路验证用)               │
│   ├── kklog\                        测试日志与反馈(核心输出目录,见 §7)      │
│   │     ├── TestReport.yaml         最终测试报告                             │
│   │     ├── kk_process.yaml         各用例实时状态                            │
│   │     ├── Policy.log / kk_full.log 主流程与用例流水                        │
│   │     ├── md5sum_testreport + testreport.encrypted  报告校验件             │
│   │     └── <用例名>.log / Diagnosis*.log / *Check.log 等                    │
│   └── kkout                         启动命令 stdout/stderr 重定向文件        │
└──────────────────────────────────────────────────────────────────────────────┘
```

**链路闭环时序**(一次完整测试):

| 步骤 | 执行者 | 动作 | 产物 |
|---|---|---|---|
| 1 发送脚本 | run_test.py `start_kk` | pkill 残留 → `mkdir -p kklog` → 后台执行 `kk_start_cmd` | kk 进程启动 |
| 2 初始化 | KK | init 检查 / 健康检查 / beforetest 创建 | kklog/beforetest、init 日志 |
| 3 并行组 | KK | Parallel=1 用例同时开跑 | 各用例 .log |
| 4 串行组 | KK | Parallel=0 用例依次执行(并行组结束后) | 各用例 .log |
| 5 收尾判定 | KK | judge_and_report: 汇总 → md5 → openssl 加密 | TestReport.yaml、md5sum_testreport、testreport.encrypted |
| 6 进程退出 | KK | 全部用例判定完成,主进程退出 | — |
| 7 轮询检测 | run_test.py `wait_kk_finish` | 每 `kk_poll_interval` 秒检查 `ps \| grep kk.py`,进程消失即结束 | 结束时间 |
| 8 报告回拉 | run_test.py `fetch_kk_report` | SFTP/SSH 拉取 TestReport 等 → 本地归档 | logs\kk_run\<stamp>\ |
| 9 结果判定 | run_test.py `parse_kk_result` | 解析 FinalResult 打印 PASS/FAIL | 退出码 0/1 |

---

## 2. 环境与前置条件

| 项 | 要求 | 本环境实际值 |
|---|---|---|
| 本地 OS | Windows(可运行 python3) | Windows + Python 3.9 |
| 本地依赖 | `paramiko`、`pyyaml`(无则 `pip install paramiko pyyaml`) | 已装 |
| DUT OS | Linux 服务器(DUT),SSH 可达 | 192.168.70.110, alios7,kernel 4.19.91-009.ali4000 |
| DUT 账号 | root,SSH 密码登录 | root / <现场填写> |
| DUT python | 2.7(KK 包要求;查询脚本需兼容 py2 语法) | python 2.7 |
| KK 包 | 3.3.2,位于本地包目录 + 部署到 DUT | 本地 `D:\MOC1.5&&2.0KK\moc2.0金刚离线包\kingkong_3.3.2` → DUT `/home/kk/kingkong_3.3.2` |

> 关键约束: **同一 kklog 目录同时只允许一个 kk 实例**。测试期间严禁手动再开一个
> `python kk.pyc`(会破坏 beforetest/health,导致健康监控失败、stress 被终止、结果 FAIL)。

---

## 3. 配置说明

### 3.1 `config/kk_test.yaml`

| 字段 | 默认/示例 | 说明 |
|---|---|---|
| `kk_host` | `""` | DUT OS IP;留空 = 复用 `dev.yaml` 的 `ssh_oshost` |
| `kk_user` / `kk_password` | `""` | 留空 = 复用 dev.yaml 的 `ssh_osuser` / `ssh_ospass` |
| `kk_remote_dir` | `/home/kk/kingkong_3.3.2` | KK 包在 DUT 的部署目录 |
| `kk_local_dir` | `D:\MOC1.5&&2.0KK\moc2.0金刚离线包\kingkong_3.3.2` | 本地包目录(`--mode deploy` 用) |
| `kk_auto_deploy` | `true` | 检测到 DUT 缺包时自动打包上传 |
| `kk_start_cmd` | `setsid nohup python kk.pyc -m default -t default -c testcase/testcase_full.yaml > kkout 2>&1 < /dev/null &` | 启动命令(相对 remote_dir;`< /dev/null` 必须,否则后台进程占住 SSH channel 导致超时) |
| `kk_poll_interval` | `60` | 轮询间隔(秒) |
| `kk_max_wait_hours` | `48` | 最大等待时长,超时判 TIMEOUT |

### 3.2 连接信息来源优先级

`kk_test.yaml` 显式字段 > `config/settings.py` 的 `get_env_config()`(dev.yaml 的 `ssh_oshost`/`ssh_osuser`/`ssh_ospass`)。

---

## 4. 部署与启动

### 4.1 部署 KK 包到 DUT

```bash
# 方式 A: 自动打包上传(run_test.py 内置)
python run_test.py --mode deploy
# 方式 B: 手动(等价于 deploy 的内部动作)
scp -r kingkong_3.3.2 root@192.168.70.110:/home/kk/ && ssh root@192.168.70.110 "chmod -R +x /home/kk/kingkong_3.3.2"
```

### 4.2 启动测试

```bash
# 全量测试(使用 testcase_full.yaml)
python run_test.py --mode kk

# 自定义用例文件/命令(临时覆盖,不改配置文件)
python run_test.py --mode kk --kk-cmd "setsid nohup python kk.pyc -m default -t default -c testcase/testcase_smoke.yaml > kkout 2>&1 < /dev/null &"

# 本地模拟演练(不连 DUT,验证脚本流程)
python run_test.py --mode kk --dry-run
```

### 4.3 交互菜单

```bash
python run_test.py
# 1) FCT   2) KK   3) FCT+KK   4) 部署   5) 修复权限   0) 退出
```

### 4.4 手动启动(不经过 run_test.py)

```bash
# 正确姿势(缺一不可):
pkill -f kk.py
rm -rf /home/kk/kingkong_3.3.2/kklog          # 清历史残留(否则用例被上次 PASS 跳过)
mkdir -p /home/kk/kingkong_3.3.2/kklog        # 必须存在,否则 import 期即崩溃
cd /home/kk/kingkong_3.3.2 && python kk.pyc -m default -t default -c testcase/testcase_full.yaml
```

> `-c` 必填;裸 `python kk.pyc` 会把 `Default` 当配置文件路径 → `Init Check File Fail: 'Default'`。
> 想要后台运行且断开 SSH 不中断: `setsid nohup python kk.pyc ... > kkout 2>&1 < /dev/null &`

---

## 5. TestPlan(testcase yaml)编写

### 5.1 格式

```yaml
Version: 2020102911
Default:
    - {Name: StorageStressTest, Fail_Continue: '1', Tolerant: '0', Parallel: '1', TestLimit: '300'}
    - {Name: CpuPerfTest,       Fail_Continue: '1', Tolerant: '0', Parallel: '0', TestLimit: 'Default'}
```

### 5.2 字段语义

| 字段 | 取值示例 | 说明 |
|---|---|---|
| `Name` | 用例类名 | 必须与 `testcase/*.pyc` 类名一致 |
| `Parallel` | `'0'` / `'1'` | 1=并行组(同时开跑);0=串行组(并行组结束后按 yaml 顺序执行) |
| `TestLimit` | `'Default'` / `'21600'` / `'Default&1&Waive'` | 时长:数字=秒;`&1&Waive`=无量纲可豁免;Default 由各用例内部定义(如 SinePower 30min、Dynamic 1h) |
| `Fail_Continue` | `'0'` / `'1'` | 0=失败即中断整轮;1=失败继续后续用例 |
| `Tolerant` | `'0'` | 容错等级(默认 0) |

### 5.3 链路验证用的 smoke 计划(DUT 已就位: `testcase/testcase_smoke.yaml`)

```yaml
Version: 2020102911
Default:
    - {Name: StorageStressTest, Fail_Continue: '1', Tolerant: '0', Parallel: '1', TestLimit: '300'}
    - {Name: CpuPerfTest,       Fail_Continue: '1', Tolerant: '0', Parallel: '0', TestLimit: 'Default'}
```

约 8~10 分钟可完成一轮:StorageStress(5 分钟真写 /dev/sda)+ 串行组收尾。验证闭环专用,不占全量时间。

---

## 6. 执行与验证流程(链路闭环)

### 6.1 一次性完整验证步骤

1. **确认 DUT 空闲**: `ssh root@192.168.70.110 "ps aux | grep kk.py | grep -v grep | wc -l"` → 0
2. **发起测试**(本地):
   ```bash
   cd D:\kunlun
   python run_test.py --mode kk --kk-cmd "setsid nohup python kk.pyc -m default -t default -c testcase/testcase_smoke.yaml > kkout 2>&1 < /dev/null &"
   ```
3. **观察启动**(日志中出现):
   - `[KK] 确保 kklog 目录存在...`(mkdir 防御生效)
   - `[KK] 启动成功, 开始轮询...`(start_kk 3 次探测到进程)
4. **观察执行**(每 60s 打印 kkout tail + kk_process.yaml):
   - kk_process.yaml 出现用例 `StartTime`/`Result: RUNNING`
5. **观察结束与回拉**:
   - `[KK] 测试结束, 结果: PASS`(或 FAIL)
   - `[KK] 报告与日志已保存到: D:\kunlun\logs\kk_run\20260814_xxxxxx\`
6. **人工复核 DUT 反馈文件**(见 §7)
7. **回归**: 本地 `python run_test.py --mode kk --dry-run` 校验脚本自身不回归

### 6.2 实测参考(2026-08-14 smoke 轮)

| 时刻 | 事件 |
|---|---|
| 18:38:53 | 发送脚本,kk 启动(init) |
| 18:39:30 | StorageStressTest 开始(并行组) |
| 18:45:05 | StorageStressTest PASS(5m20s,fio random read/write) |
| 18:46:28 | FinalResult 生成(PASS, ErrorCode 全 F 为阶段正常值) |
| 18:47:01 | kk 进程退出 → run_test.py 检测 |
| 18:47:06 | 报告回拉完成,本地归档,判定 PASS, exit 0 |

---

## 7. 日志反馈与结果解读(核心)

### 7.1 反馈文件位置

**DUT 侧**: `/home/kk/kingkong_3.3.2/kklog/`
**本地侧**: `D:\kunlun\logs\kk_run\<YYYYMMDD_HHMMSS>\`

### 7.2 文件清单与作用

| 文件 | 作用 |
|---|---|
| `TestReport.yaml` | **最终报告(判定依据)**。含每个用例 Result/StartTime/EndTime/ErrorMessage + FinalResult + SystemInfo |
| `md5sum_testreport` + `testreport.encrypted` | 报告完整性校验: 对 TestReport 算 md5,再用 `tools/Others/Public_key/rsa_pub.pem` 加密;服务器用 `tools/rsa_pri.pem` 解密比对,防篡改。**存在 = 收尾流程走完** |
| `kk_process.yaml` | 各用例实时状态(测试中可 tail 观察进度) |
| `Policy.log` | 主流程日志(启动参数、每条命令、judge_and_report) |
| `kk_full.log` | 用例执行流水 |
| `<用例名>.log` | 单用例明细(如 StorageStressTest.log) |
| `Diagnosis*.log` | 失败诊断(Cpu/Memory/Storage/Venus) |
| `PCIeCheck/SensorCheck/SELCheck/SASCheck/NvmeLogCheck/SmartLogCheck.log` | 硬件巡检结果 |
| `init.log` / `InitCheckTest.log` / `DataAnalysis.log` | 初始化 / 健康检查 / 数据分析 |
| `kkout` | 启动命令 stdout/stderr |

### 7.3 TestReport.yaml 判读

```yaml
FinalResult:
  Result: PASS|FAIL        # ← 整轮结论
  ErrorCode: '0xFFFFFFFFFFFFFFFFFFFFFFFFF'   # 全 F 为综合/阶段掩码,不以它单独判 FAIL
  ErrorMessage: []         # 失败明细(FAIL 时非空)
  StartTime / EndTime:     # 整轮起止
SystemInfo:
  machine_type: J44, cpu_type: Intel(R) Xeon(R) CPU D-1533N @ 2.10GHz, ...
StorageStressTest:
  Result: PASS
  StartTime: '2026-08-14 18:39:30'
  EndTime: '2026-08-14 18:45:05'
```

**判定顺序**: ① `FinalResult.Result` → ② FAIL 时看对应用例 `ErrorMessage` → ③ 看该用例 `.log` + `Diagnosis*.log`。

### 7.4 run_test.py 判定与退出码

- `parse_kk_result`: 优先后端报告(FinalResult/result 字段)→ 文本兜底(fail/pass 关键字)→ UNKNOWN
- 退出码: PASS=0, FAIL=1, TIMEOUT/异常=1(供 CI 流水线使用)

---

## 8. 注意事项与故障排查

| 现象 | 原因 | 处理 |
|---|---|---|
| 测试中途全部 stress 被 "Terminated due to fail of other testcase",健康监控 IOError | 测试期间开了第二个 kk 实例,其 init 删除了 `kklog/beforetest/health` | 严禁双实例;测试中不做任何 kklog 清理 |
| 启动即崩 `IOError: [Errno 2] .../kklog/install_aliflash.log` | kklog 目录不存在(import 期 put_kklog 写日志失败) | `mkdir -p kklog`(run_test.py 已内置) |
| 用例显示 "already passed, skip",串行 perf 组不真跑 | kklog 里残留上次 TestReport 的 PASS | 开跑前 `rm -rf kklog` |
| `Init Check File Fail: 'Default'` | 裸 `python kk.pyc` 缺 `-c` 参数 | 必须带 `-c testcase/xxx.yaml` |
| CpuPerfTest 判 FAIL | 离线无 speccpu/specjbb 基准 | 预期行为;`Fail_Continue='1'` 会继续 |
| MemStressTest 判 FAIL | DUT 缺 gcc/kernel-devel,`alimemreg.ko` 无法编译 | 预期行为;已设 Fail_Continue='1' 继续 |
| 本地查询脚本报 SyntaxError | DUT 是 python2.7(如列表推导内 print 不允许) | 脚本用 py2 兼容写法 |
| cmd 执行 `python -c "..."` 报错/转义错乱 | cmd 引号规则(反斜杠/`&&`) | 长命令写成临时 .py 脚本再执行;输出重定向到文件后分段读 |
| 轮询显示测试超时(TIMEOUT) | 超过 `kk_max_wait_hours` | 调整配置;或 SSH 检查 DUT 进程与 kk_process.yaml 确认是否僵死 |

---

## 9. 闭环验证清单(Checklist)

- [ ] DUT 空闲(无 kk 进程)、网络 SSH 可达
- [ ] `config/kk_test.yaml` 连接信息与启动命令正确
- [ ] DUT 上 KK 包已部署(`--mode deploy` 或手动),`chmod -R +x` 已执行
- [ ] 执行 smoke 验证: `run_test.py --mode kk --kk-cmd "…testcase_smoke.yaml…"`
- [ ] 日志出现 `[KK] 启动成功, 开始轮询...`
- [ ] kk_process.yaml 出现用例 RUNNING/起始时间
- [ ] 进程退出后出现 `[KK] 测试结束, 结果: PASS|FAIL`
- [ ] 本地 `logs\kk_run\<stamp>\TestReport.yaml` 已生成且内容完整
- [ ] DUT `kklog\` 下存在 `TestReport.yaml` + `md5sum_testreport` + `testreport.encrypted`(收尾校验件)
- [ ] 全量测试前已清 kklog(避免 PASS 残留 skip);测试期间不开第二实例
- [ ] `python run_test.py --mode kk --dry-run` 回归通过(本地脚本自检)

---

## 附: 常用命令速查

```bash
# 本地
python run_test.py --mode deploy                          # 部署
python run_test.py --mode kk                              # 全量测试
python run_test.py --mode kk --dry-run                    # 本地演练
python run_test.py --mode permfix                         # 修复 DUT（card） 包权限

# DUT
tail -f /home/kk/kingkong_3.3.2/kklog/Policy.log          # 主流程
cat /home/kk/kingkong_3.3.2/kklog/kk_process.yaml         # 用例进度
cat /home/kk/kingkong_3.3.2/kklog/TestReport.yaml         # 最终报告
md5sum -c <(cat kklog/md5sum_testreport)                  # 校验报告 md5
```