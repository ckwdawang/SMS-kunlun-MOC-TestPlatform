# kunlun 测试平台 —— 打包部署到测试主机操作文档(当前程序专属)

> 本文档针对**当前版本的 kunlun 测试平台**(含 SSH 长连接会话管理改造)在离线测试主机上的打包与部署。
> 通用打包方法论见同目录 `PACKAGE_STRATEGY_GENERIC.md`。

## 1. 程序概述

| 项 | 内容 |
|---|---|
| 程序 | kunlun 测试平台(测试执行器 + FCT 用例集) |
| 入口 | `run_test.py`(KK 下发链路 + FCT 链路 + 菜单);`TestRunner.py`(FCT 用例执行) |
| 用例 | `testcase/` 下 59 个用例(BMC/OS/PC 功能检查) |
| 连接模型 | **SSH 长连接会话管理**:测试全程在 BMC/OS/PC 间复用连接,结束统一断开(`tool/session_manager.py`) |
| 用例执行 | **子进程化(2026-08-27 起)**: 每个用例在独立 spawn 子进程执行,超时用 `join(timeout)+terminate()` 强杀;不依赖 func-timeout/SIGALRM;并行/串行均适用 |
| 配置 | `config/env/dev.yaml`(devices/baseline/global_tools 三分区,KK 式结构) |
| 版本要求 | Python 3.9 编译/运行(pyc 与版本强绑定) |

## 2. 打包机环境(Windows 控制机)

- Python 3.9(本机 `C:\Users\Administrator\AppData\Local\Programs\Python\Python39`)
- 依赖: `paramiko`、`pyyaml`(打包机仅编译用,运行依赖在目标机安装)

## 3. 打包步骤

```bat
python D:\kunlun\build_pkg.py --src D:\kunlun --out D:\kunlun\dist\kunlun_linux.zip
```

打包脚本 `build_pkg.py` 执行流程(仿金刚包 compile_all.sh):

1. 复制源码到临时目录(排除 `.venv/.git/__pycache__/dist/logs/runs`、`build_pkg.py` 与 `replay_*.log` 调试残留)
2. `compileall` 编译全部 `.py` → `.pyc`
3. pyc 从 `__pycache__` 移回源目录同级(去版本后缀,如 `run_test.cpython-39.pyc` → `run_test.pyc`)
4. **删除全部 `.py` 源码**(仅保留 pyc 与配置/资源)
5. **冒烟测试(2026-08-27 起,默认开启)**: 在 pyc-only 构建目录内实际启动一次 spawn 子进程执行临时假用例,验证「pyc 模块导入 + 用例子进程化机制」在打包产物中可用;失败即终止打包(`--no-smoke` 可跳过)
6. 打成 `kunlun_linux.zip`(约 0.4 MB)

产物内容(约 106 个文件): 92 个 `.pyc` + `config/`(dev.yaml / kk_test.yaml / test_plan.yaml / settings.pyc / result.pyc)+ `testcase/*.pyc`(59)+ `tool/`(ssh_runner / session_manager / command_runner / blacklist_check)+ `util/` + `Log/` + `requirements.txt` + 文档(`README.md`/`KK_TEST_SET.md`/`PACKAGE_DEPLOY_SPEC.md` 等)

> 注意: 打包命令须在源码目录或带全路径执行,`build_pkg.py` 不存在于目标目录。

## 4. 交付文件清单(需拷贝到测试主机)

| 文件 | 大小 | 说明 |
|---|---|---|
| `kunlun_linux.zip` | 0.2 MB | 程序本体(见上) |
| `Miniconda3-py39_4.9.2-Linux-x86_64.sh` | 61 MB | **Python 3.9 离线安装器**(base 环境即 3.9,自包含无需联网) |
| `wheels/` 目录(8 个包) | ~15 MB | 离线依赖(见下;func-timeout 已移除) |

`wheels/` 内容(pip download 生成,目标机 `--no-index` 安装;2026-08-27 起已移除 func-timeout):

```
bcrypt-5.0.0-cp39-abi3-manylinux2014_x86_64.whl
cffi-2.0.0-cp39-cp39-manylinux2014_x86_64.whl
cryptography-43.0.3-cp39-abi3-manylinux_2_17_x86_64.whl
invoke-3.0.3-py3-none-any.whl
paramiko-5.0.0-py3-none-any.whl
pycparser-2.23-py3-none-any.whl
pynacl-1.6.2-cp38-abi3-manylinux2014_x86_64.whl
pyyaml-6.0.3-cp39-cp39-manylinux2014_x86_64.whl
```

打包机重新生成 wheels 的命令:

```bat
pip download pyyaml paramiko --only-binary=:all: --platform manylinux2014_x86_64 --platform manylinux1_x86_64 --platform any --python-version 39 --implementation cp --abi cp39 --abi none --dest wheels
```

## 5. 测试主机离线部署步骤(Ubuntu 16.04 / Python 3.5.2,无外网)

```bash
# ① 安装 Python 3.9(用户目录,无需 root;不触碰系统自带 3.5.2)
bash Miniconda3-py39_4.9.2-Linux-x86_64.sh -b -p $HOME/miniconda3

# ② 离线安装依赖(必须指向 wheels 目录;func-timeout 已弃用,不再需要)
cd <wheels所在目录>
$HOME/miniconda3/bin/pip install --no-index --find-links ./wheels pyyaml paramiko

# ③ 解压程序
mkdir -p ~/kunlun && cd ~/kunlun
unzip -o <拷贝路径>/kunlun_linux.zip

# ④ 修改环境配置(关键!)
vi config/env/dev.yaml
#   devices.bmc / devices.os / devices.pc 的 host/user/pass 按目标环境填写
#   baseline/global_tools 阈值可按需调整

# ⑤ 验证版本
$HOME/miniconda3/bin/python --version    # 必须 Python 3.9.x

# ⑥ 运行
$HOME/miniconda3/bin/python run_test.pyc           # 交互菜单(1=FCT, 2=KK)
$HOME/miniconda3/bin/python run_test.pyc --mode kk # 直接跑 KK 链路
```

## 6. 运行验证(推荐顺序)

```bash
# ① 程序自检: pyc 包导入 + 配置展开
$HOME/miniconda3/bin/python -c "from config.settings import ENV_CONFIG as C; from testcase import BMC_Version_Check; from tool.session_manager import SessionManager; print(C.get('ssh_host'), C.get('ssh_oshost'))"

# ② 子进程化机制自检(2026-08-27 起用例走 spawn 子进程,须确认 pyc-only 环境下可用):
$HOME/miniconda3/bin/python -c "from TestRunner import run_module_test; from Log.logger import set_run_log_dir; import tempfile; d=tempfile.mkdtemp(); set_run_log_dir(d); print(run_module_test('BMC_Version_Check', 3, 'smoke', d))"
#    期望: 3 秒内返回,如 ('FAIL', '测试超时（3 秒）...') 即说明 spawn 子进程已正常启动并执行;
#    若立刻报 AttributeError/ImportError 类错误,说明子进程化在目标机不可用(多为版本/路径问题)

# ③ 小批量 FCT(验证 SSH 长连接切换): 临时替换 config/test_plan.yaml 为
#    BMC_Version_Check → BMC_CPU_CHECK → OS_CPU_Info_Check → OS_Disk_Check
$HOME/miniconda3/bin/python TestRunner.pyc

# ④ 全量 FCT / KK 链路
$HOME/miniconda3/bin/python run_test.pyc
```

## 7. 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `RuntimeError: Bad magic number in .pyc file` | 解释器不是 3.9(系统 python 是 2.7/3.5.2) | 必须用 `$HOME/miniconda3/bin/python` 运行 |
| 选 FCT(1)后报 `TestRunner.py` 找不到 | 旧包 bug: run_fct 写死调用 .py | 当前版本已自动选 `TestRunner.pyc`,重新解压新 zip |
| 用例连不上设备 | dev.yaml 未按目标环境改 | 检查 `devices.*.host/user/pass` |
| pip 装依赖失败 | 未用 `--no-index --find-links` | 按第 5 节 ② 执行 |
| 用例进程异常/超时不生效 | 旧包仍依赖 func-timeout 或子进程化未生效 | 确认解压的是 **2026-08-27 之后**打包的 zip;超时已改为子进程 `join+terminate`,不再需要 func-timeout |
| 用例超时后无失败日志 | 子进程被强杀,来不及写日志 | 主进程会 `write_case_log()` 补记,查 `logs/runs/<时间戳>/<用例>.log` 尾部 |

## 8. 重新打包(代码有更新时)

```bat
:: 源码目录修改后,在打包机重新执行
::: 默认会跑冒烟测试(验证 pyc 导入 + spawn 子进程执行),失败则终止打包;--no-smoke 可跳过
python D:\kunlun\build_pkg.py --src D:\kunlun --out D:\kunlun\dist\kunlun_linux.zip
:: 新 zip 覆盖测试主机 ~/kunlun(配置改动请先备份 dev.yaml)
```

## 9. 关键约束提醒

1. **pyc 与 Python 3.9 强绑定**: 打包机与目标机解释器版本必须一致;目标机若改其他版本,需在目标机上用源码重新编译打包
2. **离线依赖链**: paramiko → bcrypt/cryptography/pynacl/cffi/pycparser/invoke/six, wheels 必须齐全(清单见第 4 节)
3. **配置为明文**: dev.yaml 含账号密码,属交付正常范围,勿提交公开仓库
4. KK 金刚包不在测试主机: 它部署在 DUT(`/home/kk/kingkong_3.3.2`),测试主机通过 SSH 下发(`--mode deploy` 可自动部署,需配置 `kk_local_dir`)