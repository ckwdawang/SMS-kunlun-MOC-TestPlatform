# KK V2.0 日志拉取更新文档

> 更新日期: 2026-09-02
> 适用范围: run_test.py KK 链路日志拉取
> 涉及文件: run_test.py (fetch_kk_report / FakeSSH / run_fct)

---

## 一、更新背景

### 1.1 问题发现

当前 `run_test.py` 的 `fetch_kk_report()` 函数在 KK 测试完成后,仅拉取 3 个文件到本地:

| 文件 | 大小 | 状态 |
|------|------|------|
| TestReport.yaml | ~9KB | ✅ 已拉取 |
| kk_process.yaml | ~6KB | ✅ 已拉取 |
| logs_list.txt | ~12B | ❌ 内容错误(ls logs 而非 kklog) |

而 DUT 上 `/home/kk/kingkong_<version>/kklog/` 目录实际包含 **79 个文件、约 800KB** 的完整测试日志,包括逐用例日志、策略执行日志、诊断快照等,均未被拉取。

### 1.2 影响

- 排查测试失败原因时,无法在本地查看详细日志
- Policy.log (KK 策略执行日志) 未拉取,无法分析 KK 框架行为
- before_test/ 目录 (测试前系统快照) 未拉取,无法做测试前后对比
- 诊断日志 (dmesg, dmidecode, lspci 等) 未拉取,硬件问题定位困难

---

## 二、修复方案

### 2.1 核心思路

**DUT 上打包 → SFTP 拉取归档 → 本地解压**

```
DUT (kklog/)  ──tar -czf──>  /tmp/kklog_<stamp>.tar.gz
                                    │
                              SFTP get
                                    │
                                    ▼
                          本地 kk_run/<stamp>/kklog.tar.gz
                                    │
                              tarfile 解压
                                    │
                                    ▼
                          本地 kk_run/<stamp>/kklog/
                          ├── TestReport.yaml
                          ├── Policy.log
                          ├── *.log (逐用例)
                          ├── before_test/
                          └── ... (共 79 个文件)
```

### 2.2 失败降级

SFTP 失败时自动降级为逐文件拉取 (fallback),确保日志不丢失:

```python
def _fetch_kklog_fallback(ssh, remote_kklog, local_dir):
    # 1. 拉取关键报告文件 (TestReport.yaml, Policy.log, ...)
    # 2. 动态发现并拉取所有 *.log (逐用例日志)
    # 3. 拉取 before_test/ 子目录
```

---

## 三、修改清单

### 3.1 fetch_kk_report() — 重写

**位置**: run_test.py:244-330

**新流程**:

| 步骤 | 操作 | 说明 |
|------|------|------|
| 1 | `cat kklog/TestReport.yaml` | 快速拉取报告用于结果判定 |
| 2 | `tar -czf /tmp/kklog_<stamp>.tar.gz -C <dir> kklog` | DUT 上打包整个 kklog |
| 3 | SFTP `sftp.get(remote_tar, local_tar)` | 拉取 tar.gz 到本地 |
| 4 | `tarfile.extractall()` | 本地解压到 kklog/ 子目录 |
| 5 | `rm -f /tmp/kklog_<stamp>.tar.gz` | 清理 DUT 临时文件 |
| 6 | 拉取 kkout, kk_process.yaml | 补充外层日志 |

**新增辅助函数**: `_fetch_kklog_fallback()` — SFTP 失败时的降级方案

### 3.2 FakeSSH — 新增 SFTP 兼容

**位置**: run_test.py:95-155

dry-run 模式下支持 SFTP 调用,避免报错:

```python
class FakeSSH:
    @property
    def client(self):
        return self

    def open_sftp(self):
        return self

    def get(self, remote, local):
        # 写空文件,后续解压逻辑走 fallback
```

### 3.3 run_fct() — 移除不存在的 import

**位置**: run_test.py:159-174

```python
# 旧: from config.settings import get_suite_info (不存在)
# 新: 内联构建 info 字典,无需外部依赖
```

### 3.4 import 行 — 清理

**位置**: run_test.py:29

```python
# 旧: from config.settings import get_env_config, get_suite_info, SUITE_DIR
# 新: from config.settings import get_env_config
```

---

## 四、拉取内容对比

### 4.1 修复前

```
kk_run/<timestamp>/
├── TestReport.yaml      (9KB)
├── kk_process.yaml      (6KB)
└── logs_list.txt        (12B)  ❌ 内容错误
```

### 4.2 修复后

```
kk_run/<timestamp>/
└── kklog/
    ├── TestReport.yaml              (9KB)    核心报告
    ├── testreport.encrypted         (256B)   加密报告
    ├── kk_process.yaml              (6KB)    进度状态
    ├── Policy.log                   (43KB)   KK 策略执行日志
    ├── InitCheckTest.log            (95KB)   初始化检查详情
    ├── kk_full_<SN>.log             (180KB)  KK 完整日志
    ├── CpuPerfTest.log              (5KB)    CPU 性能测试
    ├── StoragePerfTest.log          (6KB)    存储性能测试
    ├── StorageStressTest.log        (6KB)    存储压力测试
    ├── SinePowerStress.log          (5KB)    正弦波压力测试
    ├── CpuCTCStressTest.log         (8KB)    CTC 压力测试
    ├── SELCheck.log                 (28KB)   SEL 检查详情
    ├── SensorCheck.log              (16KB)   传感器检查
    ├── PCIeCheck.log                (29KB)   PCIe 检查
    ├── SmartLogCheck.log            (8KB)    SMART 日志检查
    ├── 20+ 逐用例 .log 文件                   每个用例独立日志
    ├── before_test/                           测试前系统快照
    │   ├── dmidecode.log           (7KB)
    │   ├── lspci_vvv.log           (33KB)
    │   ├── ifconfig                (2KB)
    │   ├── sg0_smart.log           (5KB)
    │   └── ... (14 个文件)
    ├── dmesg                                内核日志
    ├── dmidecode.log                        BIOS/内存信息
    ├── lspci_vvv.log                        PCI 设备详情
    ├── lscpu.log                            CPU 信息
    ├── messages                             系统日志
    └── md5sum_testreport                    校验和
```

---

## 五、本地路径说明

### 5.1 路径定义

```python
# run_test.py
KK_LOG_ROOT = BASE_DIR / "logs" / "kk_run"
```

### 5.2 各环境路径

| 部署环境 | BASE_DIR | 日志路径 |
|---------|----------|---------|
| Windows (本机) | `D:\kunlun` | `D:\kunlun\logs\kk_run\<timestamp>\` |
| Ubuntu (通用) | `~/kunlun` | `~/kunlun/logs/kk_run/<timestamp>/` |
| 253 测试主机 | `~/kunlun_update816` | `~/kunlun_update816/logs/kk_run/<timestamp>/` |

### 5.3 路径兼容性

- `KK_LOG_ROOT` 基于 `BASE_DIR`(run_test.py 所在目录)相对计算
- 部署到不同系统时自动适配,无需修改代码
- 日志目录结构保持一致: `logs/kk_run/<YYYYMMDD_HHMMSS>/kklog/`

---

## 六、DUT 上 KK 日志结构参考

### 6.1 MOC 1.5 (kingkong_3.6.34-48)

```
/home/kk/kingkong_3.6.34-48/kklog/     (~796KB)
├── TestReport.yaml              最终测试结果
├── testreport.encrypted         加密报告
├── kk_process.yaml              进度状态
├── Policy.log                   KK 策略执行日志
├── InitCheckTest.log            初始化检查 (94KB)
├── kk_full_<SN>.log             KK 完整日志 (180KB)
├── <用例名>.log                 逐用例日志 (20+ 个)
├── before_test/                 测试前快照 (14 个文件)
├── dmesg, messages              内核/系统日志
├── dmidecode.log, lspci_vvv.log 硬件信息
├── SELCheck.log, SensorCheck.log 硬件检查
└── md5sum_testreport            校验和
```

### 6.2 MOC 2.0 (kingkong_3.3.2)

```
/home/kk/kingkong_3.3.2/kklog/     (~1088KB)
└── (结构类似, 文件更多)
```

### 6.3 关键日志说明

| 日志文件 | 用途 | 排查场景 |
|---------|------|---------|
| `TestReport.yaml` | 最终结果 + 每用例 PASS/FAIL | 快速定位失败用例 |
| `Policy.log` | KK 策略执行过程 | KK 框架问题排查 |
| `InitCheckTest.log` | 启动前环境检查详情 | InitCheck 失败排查 |
| `kk_full_<SN>.log` | KK 完整运行日志 | 综合排查 |
| `SELCheck.log` | SEL 日志检查详情 | SEL 白名单问题 |
| `SensorCheck.log` | 传感器读取详情 | 温度/电压异常 |
| `PCIeCheck.log` | PCIe 设备检查 | PCIe 问题排查 |
| `before_test/dmesg` | 测试前内核日志 | 测试前后对比 |
| `before_test/ifconfig` | 测试前网络状态 | 网络问题排查 |

---

## 七、使用方式

### 7.1 自动拉取

KK 测试完成后自动执行,无需额外操作:

```bash
python run_test.py --mode kk                    # MOC 2.0
python run_test.py --mode kk --kk-version moc15 # MOC 1.5
```

### 7.2 查看拉取的日志

```bash
# 查看本地日志目录
dir logs\kk_run\<timestamp>\kklog\

# 查看 TestReport
type logs\kk_run\<timestamp>\kklog\TestReport.yaml

# 查看 Policy.log
type logs\kk_run\<timestamp>\kklog\Policy.log
```

### 7.3 dry-run 测试

```bash
python run_test.py --mode kk --dry-run
```

dry-run 模式下会模拟完整的拉取流程 (使用 FakeSSH),验证代码逻辑。

---

## 八、注意事项

1. **SFTP 依赖**: 真实 DUT 测试需要 paramiko SFTP 支持;如 SFTP 失败自动降级为逐文件拉取
2. **DUT 磁盘**: tar 打包在 `/tmp/` 生成临时文件,完成后自动清理
3. **本地空间**: 完整 kklog 约 80-100KB (压缩后),解压后约 800KB,无需担心空间
4. **Python 3.9**: pyc 包中 run_test.pyc 需重新打包
5. **Ubuntu 兼容**: 日志路径为相对路径,自动适配不同系统

---

## 九、相关文档

| 文档 | 路径 | 内容 |
|------|------|------|
| CLAUDE.md | `D:\kunlun\CLAUDE.md` | kunlun 平台工程文档 |
| MOC1.5_KKTest修复.md | `D:\kunlun\MOC1.5_KKTest修复.md` | MOC 1.5 KK 修复文档 |
| KKtest修复.md | `D:\kunlun\KKtest修复.md` | MOC 2.0 KK 修复文档 |
| 本文件 | `D:\kunlun\KK_V2.0_update.md` | KK 日志拉取更新文档 |
