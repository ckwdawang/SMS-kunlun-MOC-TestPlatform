# 测试程序离线打包部署 —— 通用策略文档

> 面向"需部署到离线(无外网)Linux 测试主机"的任意 Python 测试程序,
> 沉淀可复用的打包方法、依赖离线化、版本绑定与验证流程。
> 当前 kunlun 平台的具体实例见同目录 `PACKAGE_DEPLOY_SPEC.md`。

## 1. 目标与设计原则

- **一个 zip 交付**: 程序本体打包为单个 zip,目标机解压即用
- **离线可装**: Python 运行时 + 全部依赖均离线交付,目标机全程无外网
- **源码保护**: 交付 pyc 字节码,不泄露 .py 源码
- **版本强一致**: pyc 与 Python 解释器版本强绑定,打包机/目标机必须同版本

## 2. 方案选型对比

| 方案 | 原理 | 优点 | 缺点 | 适用 |
|---|---|---|---|---|
| **A. pyc 封装(推荐)** | compileall 编译 → 删 .py → zip;目标机装同版本 Python 运行 | 简单、体积小、与金刚包风格一致 | 需目标机同版本 Python;pyc 可被反编译(弱保护) | 目标机可控、可装 Python 的场景 |
| B. PyInstaller 独立可执行 | 打包解释器+依赖为单二进制 | 目标机零依赖 | **必须 Linux 环境打包**(Windows 打不出 Linux 可执行);体积大 | 目标机不能装 Python |
| C. 源码直传 | 直接交付 .py | 免编译 | 无源码保护 | 内部可控环境 |

**选型结论**: 有源码保护诉求 + 目标机可装 Python → 方案 A;彻底零依赖 → 方案 B(需 Linux 打包机/容器)。

## 3. pyc 封装通用流程(方案 A)

```
① 复制源码 → 临时目录
   - 排除: .venv/.git/__pycache__/dist/logs/测试数据 与打包脚本自身
② compileall 编译(force=True, 跳过排除目录)
③ pyc 从 __pycache__ 移回模块同级,去版本后缀
   cpython-39 格式: run_test.cpython-39.pyc → run_test.pyc
④ 删除全部 .py 源码(可选 --keep-source)
⑤ 保留非 py 资源: yaml/json/md/txt/sh(配置、文档、脚本属交付内容)
⑥ 打包 zip(压缩)
```

关键点:

- **pyc 移动而非留在 __pycache__**: 目标机直接 `import x` 需要 `x.pyc` 在模块目录(或可被 SourcelessFileLoader 找到);`__pycache__` 内的带版本后缀 pyc 同样可被加载,但移出更干净、路径可预期
- **入口文件**: `run_test.pyc` 需在包根目录,目标机 `python run_test.pyc` 直接执行
- **编译过滤**: `rx` 正则排除 `.venv/.git/__pycache__/dist/logs`,避免把第三方依赖/测试垃圾编进包

## 4. Python 版本一致性(最重要约束)

- pyc 头部 magic number 与编译版本绑定,版本不符报 `RuntimeError: Bad magic number in .pyc file`
- **更致命的隐性约束**: 源码语法也有版本下限(如 f-string 需 3.6+),旧解释器连重编译都失败
- 规则: **打包机与目标机 Python 大版本+小版本必须一致**(如 3.9 对 3.9;3.9.0 与 3.9.18 之间 magic 兼容,可互用)
- 版本对齐手段:
  1. 目标机安装与打包机同版本 Python(见第 6 节离线运行时)
  2. 或把源码 + build 脚本带到目标机,在目标机上重新编译打包

## 5. 依赖离线化(wheel 下载策略)

```bat
:: 二进制包(有 manylinux wheel): 按目标平台/版本预下载
pip download <包名> --only-binary=:all: ^
  --platform manylinux2014_x86_64 --platform manylinux1_x86_64 --platform any ^
  --python-version 39 --implementation cp --abi cp39 --abi none --dest wheels

:: 纯 Python 且无 wheel 的包(sdist): 单独下载
pip download <包名> --no-deps --no-binary=:all: --dest wheels
```

要点:

| 项 | 说明 |
|---|---|
| 平台标签 | `manylinux2014_x86_64`(要求 glibc ≥ 2.17,Ubuntu 16.04 的 2.23 满足);更老系统用 `manylinux1_x86_64` |
| abi 标签 | 纯 py 包用 `--abi none` + `py3-none-any`;扩展包用 `--abi cp39` |
| **依赖传递** | `pip download` 会连带下载依赖(paramiko → bcrypt/cryptography/pynacl/cffi/pycparser/invoke),交付时 wheels 目录需完整 |
| sdist 处理 | 无 wheel 的纯 py 包(如 func-timeout)下载 tar.gz,目标机 `pip install` 时本地构建(setuptools 由 miniconda 自带,无需网络) |
| 可选依赖 | 程序 try/except ImportError 降级处理的包(如 func-timeout)装不上不影响运行 |

目标机安装:

```bash
pip install --no-index --find-links ./wheels <包1> <包2> ...
```

## 6. Python 运行时离线交付(Miniconda 方案)

- 目标机无外网、且系统自带 Python 过老(如 Ubuntu 16.04 的 3.5.2 连 f-string 都不支持)→ 离线装 Miniconda
- **选择历史版本**: `https://repo.anaconda.com/miniconda/` 提供 `Miniconda3-py39_4.9.2-Linux-x86_64.sh` 一类带 `py39` 后缀的安装器,**base 环境即 Python 3.9,离线自包含**
- 现代版 Miniconda3-latest 的 base 是更新的 Python(如 3.12),与 3.9 编译的 pyc 不匹配 → **必须按目标版本选带 pyXX 后缀的历史安装器**
- 安装与使用:

```bash
bash Miniconda3-py39_4.9.2-Linux-x86_64.sh -b -p $HOME/miniconda3   # -b 静默,无需 root
$HOME/miniconda3/bin/pip install --no-index --find-links ./wheels ...
$HOME/miniconda3/bin/python <程序入口>.pyc
```

- 优点: 不污染系统 Python、用户目录可装、卸载即删目录

## 7. 程序兼容性要点(打包前检查清单)

- [ ] 用例/模块加载用 `importlib.import_module`(支持无源码 .pyc 加载)而非 `__import__` 路径拼接
- [ ] 子进程调用:`subprocess.run([sys.executable, "xxx.py"])` 在 pyc-only 包中会找不到 .py → **改为检测存在性自动选 .pyc,或统一 `-m 模块` 方式**
- [ ] **multiprocessing spawn 子进程(2026-08-27 起 kunlun 已采用)**: pyc-only 包中 spawn 子进程需经 `SourcelessFileLoader` 重新导入主模块与 target 函数所在模块 → **target 必须定义在可导入模块的顶层**(不能是 lambda/嵌套函数);主入口需 `if __name__ == "__main__"` 保护(Windows 下子进程会重新 import 主脚本,无保护会递归执行);传给子进程的参数须可 pickle,结果用 `mp.Queue` 回传
- [ ] 相对路径: 代码用 `Path(__file__).resolve().parent` 定位资源,不依赖 cwd
- [ ] 配置文件(含账号密码的 env yaml)属交付内容,明文保留
- [ ] 日志/报告目录(logs/runs)运行时自动创建,不入包
- [ ] 交互菜单入口与 CLI 直跑入口并存(`run_test.pyc` 裸跑出菜单、`--mode xx` 直跑)

## 8. 验证与回归流程(目标机)

```
① 版本确认:  python --version == 打包机版本
② 导入自检:  python -c "from 主模块 import X" 全链 import 一次
③ 离线依赖:  python -c "import paramiko, yaml" 无报错
④ 子进程机制: 用例子进程化时先验证 spawn 可启动(pack 机 build_pkg 已内置冒烟测试;目标机可跑一次带 timeout 的用例,返回超时 FAIL 即证明 spawn 正常)
⑤ 离线模拟:  程序自带的 dry-run 模式(如 --dry-run,本地 FakeSSH)全链路跑通
⑥ 真机小批量: 挑 2~4 个跨设备用例跑通(验证连接/切换/报告)
⑦ 全量回归:  完整计划跑一遍,对比基线
```

## 9. 常见坑清单

| 坑 | 现象 | 规避 |
|---|---|---|
| 版本不符 | Bad magic number | 打包/运行统一 3.9;目标机用 py39 Miniconda |
| 语法版本过低 | 3.5 连 f-string 都报 SyntaxError | 目标机 Python ≥ 3.6(本套件用 3.9) |
| 子进程调 .py | pyc-only 包 FileNotFound | 入口检测 .py/.pyc 自动选择 |
| spawn 子进程失败 | 主模块/`__mp_main__` 无法被重新导入(无 `__main__` 保护、target 非顶层函数) | target 定义在顶层模块;入口加 `if __name__ == "__main__"`;打包后跑 spawn 冒烟测试 |
| wheels 缺依赖 | 目标机 import paramiko 失败 | pip download 带依赖链完整交付 |
| sdist 无 wheel | pip 离线装失败 | 纯 py sdist 可装;可选依赖可降级跳过 |
| 平台标签过新 | manylinux_2_28 wheel 在 glibc 2.23 上装不上 | 下载时同时指定 manylinux2014/manylinux1 |
| 交互式安装脚本 | conda 安装卡住 | 加 `-b -p` 静默参数 |
| 打包目录错误 | zip 里混入源码或垃圾 | 排除目录清单 + 打包后核验: 0 个 .py、入口 pyc 在根 |

## 10. 交付物模板(通用)

```
<程序名>_linux.zip              # 程序本体(pyc + 配置 + 资源)
Miniconda3-py<XX>_<版本>-Linux-x86_64.sh   # Python 离线安装器(与打包机版本一致)
wheels/                         # 全部依赖(pip download 产物)
PACKAGE_DEPLOY_SPEC.md          # 专属部署文档(部署步骤/验证/FAQ)
```

交付三件套 + 文档,目标机按文档 ①~⑥ 顺序执行即可上线。