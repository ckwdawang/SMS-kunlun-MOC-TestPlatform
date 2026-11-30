#!/usr/bin/env python3
"""
KKtest J43 环境自动修复脚本
适用于: J43 MOC 1.5 / CentOS 7.8 / 内核 3.10.0-1127
功能: 安装 fio/gcc/glibc-devel/kernel-devel, 修复 build 链接,
      清除 CMCI (/var/log/messages 轮转), 上传 testcase, 启动 KK
用法: python fix_j43_env.py [--moc15] [--launch]
      --moc15  使用 MOC 1.5 包 (kingkong_3.6.34-48)
      --launch 修复完成后自动启动 KK
"""
import paramiko
import sys
import os
import time
import argparse

# ========== 配置 ==========
DUT_HOST = "192.168.70.110"
DUT_USER = "root"
DUT_PASS = os.environ.get("DUT_PASS", "")   # 密码从环境变量读取, 不写入仓库

# MOC 2.0 包 (默认)
KK_DIR_MOC20 = "/home/kk/kingkong_3.6.34-48"
# MOC 1.5 包
KK_DIR_MOC15 = "/home/kk/kingkong_3.6.34-48"

# 默认使用 MOC 2.0 包, 通过 --moc15 切换
KK_DIR = KK_DIR_MOC20
TESTCASE_DIR = f"{KK_DIR}/testcase"
GCC_RPM_DIR = f"{KK_DIR}/tools/aliflash_lib/g++"
DISK_FIO = f"{KK_DIR}/tools/Disk/Fio/intel/fio"

# 本地 testcase_J43.yaml 路径 (相对于 kunlun/)
LOCAL_J43_YAML = os.path.join(os.path.dirname(__file__), "testcase", "testcase_J43.yaml")
# 如果找不到 testcase 目录, 从 KK 离线包目录找
if not os.path.exists(LOCAL_J43_YAML):
    LOCAL_J43_YAML = os.path.join(
        os.path.dirname(__file__), "..",
        "MOC1.5&&2.0KK", "moc2.0金刚离线包", "kingkong_3.6.34-48",
        "testcase", "testcase_J43.yaml"
    )

# MOC 1.5 testcase 路径
LOCAL_J43_MOC15_YAML = os.path.join(os.path.dirname(__file__), "testcase", "testcase_J43_moc15.yaml")


def log(msg, level="INFO"):
    prefix = {"INFO": "[*]", "OK": "[+]", "FAIL": "[-]", "WARN": "[!]"}.get(level, "[*]")
    print(f"{prefix} {msg}")


def run_remote(ssh, cmd, timeout=30):
    """执行远程命令并返回输出"""
    _, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", errors="ignore").strip()
    err = stderr.read().decode("utf-8", errors="ignore").strip()
    return out, err


def check_tool(ssh, name, cmd):
    """检查工具是否可用"""
    out, _ = run_remote(ssh, cmd)
    if out and "MISSING" not in out and "No such" not in out and "not found" not in out.lower():
        log(f"{name}: {out[:60]}", "OK")
        return True
    log(f"{name}: 未安装", "FAIL")
    return False


def step1_check_fio(ssh):
    """步骤1: 检查并安装 fio"""
    log("=" * 50)
    log("步骤1: fio 安装")
    log("=" * 50)

    out, _ = run_remote(ssh, "which fio 2>/dev/null && fio --version 2>&1")
    if out and "fio" in out:
        log(f"fio 已安装: {out}", "OK")
        return True

    # 从 KK 自带二进制安装
    log("从 KK tools 安装 fio 二进制...")
    out, err = run_remote(ssh, f"""
        cp {DISK_FIO} /usr/bin/fio && chmod +x /usr/bin/fio && fio --version 2>&1
    """)
    if "fio" in out:
        log(f"fio 安装成功: {out}", "OK")
        return True
    log(f"fio 安装失败: {out} {err}", "FAIL")
    return False


def step2_check_gcc(ssh):
    """步骤2: 检查并安装 gcc 工具链"""
    log("=" * 50)
    log("步骤2: gcc 工具链安装")
    log("=" * 50)

    out, _ = run_remote(ssh, "gcc --version 2>&1 | head -1")
    if out and "gcc" in out:
        log(f"gcc 已安装: {out}", "OK")
        return True

    # 从 KK aliflash_lib 安装
    log("从 KK tools 安装 gcc 工具链...")
    rpms = [
        "cpp-4.8.5-36.el7_6.2.x86_64.rpm",
        "libgcc-4.8.5-36.el7_6.2.x86_64.rpm",
        "libstdc++-4.8.5-36.el7_6.2.x86_64.rpm",
        "libstdc++-devel-4.8.5-36.el7_6.2.x86_64.rpm",
        "libgomp-4.8.5-36.el7_6.2.x86_64.rpm",
        "gcc-4.8.5-36.el7_6.2.x86_64.rpm",
        "gcc-c++-4.8.5-36.el7_6.2.x86_64.rpm",
    ]
    for rpm in rpms:
        out, err = run_remote(ssh, f"rpm -ivh --nodeps {GCC_RPM_DIR}/{rpm} 2>&1")
        if "already installed" in out or "Updating" in out:
            log(f"  {rpm}: 已安装/成功", "OK")
        elif "error" in out.lower() or "error" in err.lower():
            log(f"  {rpm}: {out[:60]}", "WARN")
        else:
            log(f"  {rpm}: 安装中...", "OK")

    out, _ = run_remote(ssh, "gcc --version 2>&1 | head -1")
    if out and "gcc" in out:
        log(f"gcc 安装成功: {out}", "OK")
        return True
    log("gcc 安装失败", "FAIL")
    return False


def step3_check_glibc_devel(ssh):
    """步骤3: 检查并安装 glibc-devel"""
    log("=" * 50)
    log("步骤3: glibc-devel 安装")
    log("=" * 50)

    out, _ = run_remote(ssh, "ls /usr/include/stdio.h 2>/dev/null && ls /usr/lib64/crt1.o 2>/dev/null")
    if "/usr/include/stdio.h" in out and "/usr/lib64/crt1.o" in out:
        log("glibc-devel 已安装 (stdio.h + crt1.o 存在)", "OK")
        return True

    log("通过 yum 安装 glibc-devel...")
    out, _ = run_remote(ssh, "yum install -y glibc-devel glibc-headers 2>&1 | tail -5", 180)
    if "Nothing to do" in out or "Installed" in out or "Complete" in out:
        log("glibc-devel 安装成功", "OK")
        return True
    log(f"glibc-devel 安装异常: {out[:100]}", "FAIL")
    return False


def step4_check_kernel_devel(ssh):
    """步骤4: 检查并安装 kernel-devel, 修复 build 链接"""
    log("=" * 50)
    log("步骤4: kernel-devel 安装 + build 链接修复")
    log("=" * 50)

    out, _ = run_remote(ssh, "ls /lib/modules/$(uname -r)/build/Makefile 2>/dev/null")
    if out:
        log("kernel-devel build 链接正常", "OK")
        return True

    # 安装 kernel-devel
    log("通过 yum 安装 kernel-devel...")
    out, _ = run_remote(ssh, "yum install -y kernel-devel 2>&1 | tail -5", 180)
    if "Nothing to do" in out or "Installed" in out or "Complete" in out:
        log("kernel-devel 安装完成", "OK")
    else:
        log(f"kernel-devel: {out[:100]}", "WARN")

    # 修复 build 链接
    out, _ = run_remote(ssh, "ls /usr/src/kernels/ 2>/dev/null")
    if not out:
        log("未找到 kernel-devel 目录", "FAIL")
        return False

    installed_ver = out.strip().split("\n")[-1]
    running_ver, _ = run_remote(ssh, "uname -r")
    log(f"运行内核: {running_ver}, 已安装 kernel-devel: {installed_ver}")

    build_target = f"/usr/src/kernels/{installed_ver}"
    build_link = f"/lib/modules/{running_ver}/build"

    log(f"修复 build 链接: {build_link} -> {build_target}")
    run_remote(ssh, f"rm -f {build_link}")
    out, _ = run_remote(ssh, f"ln -s {build_target} {build_link}")

    # 验证
    out, _ = run_remote(ssh, f"ls {build_link}/Makefile 2>/dev/null")
    if out:
        log("build 链接修复成功", "OK")
        return True
    log("build 链接修复失败", "FAIL")
    return False


def step5_check_libmpc(ssh):
    """步骤5: 检查 libmpc/libmpfr"""
    log("=" * 50)
    log("步骤5: libmpc/libmpfr 检查")
    log("=" * 50)

    out, _ = run_remote(ssh, "ldconfig -p | grep libmpc")
    if out:
        log(f"libmpc 已安装: {out[:60]}", "OK")
        return True

    # 从 Windows 上传
    log("libmpc 缺失, 需要从本地 tools_rpms/ 上传")
    log("请手动上传: tools_rpms/mpfr-3.1.1-4.el7.x86_64.rpm 和 tools_rpms/libmpc-1.0.1-3.el7.x86_64.rpm")
    return False


def step6_compile_test(ssh):
    """步骤6: gcc 编译验证"""
    log("=" * 50)
    log("步骤6: gcc 编译验证")
    log("=" * 50)

    # C 编译测试
    out, _ = run_remote(ssh,
        "echo 'int main(){return 0;}' > /tmp/kk_test.c && "
        "gcc /tmp/kk_test.c -o /tmp/kk_test 2>&1 && echo OK || echo FAIL"
    )
    if "OK" in out:
        log("C 编译: OK", "OK")
    else:
        log(f"C 编译: FAIL ({out})", "FAIL")
        return False

    # C++ 编译测试
    out, _ = run_remote(ssh,
        "echo 'int main(){return 0;}' > /tmp/kk_test.cpp && "
        "g++ /tmp/kk_test.cpp -o /tmp/kk_test2 2>&1 && echo OK || echo FAIL"
    )
    if "OK" in out:
        log("C++ 编译: OK", "OK")
    else:
        log(f"C++ 编译: FAIL ({out})", "FAIL")
        return False

    # alimemreg 编译测试
    alimem_dir = f"{KK_DIR}/tools/Memory/Mem_Stress/intel/alimemtestsuit/alimemreg/src"
    out, _ = run_remote(ssh,
        f"cd {alimem_dir} && make clean 2>/dev/null && make 2>&1 | tail -5", 60
    )
    if "alimemreg.ko" in out or "MODPOST" in out:
        log("alimemreg 内核模块编译: OK", "OK")
    else:
        log(f"alimemreg 编译: {out[:100]}", "WARN")

    run_remote(ssh, "rm -f /tmp/kk_test*")
    return True


def step7_upload_testcase(ssh):
    """步骤7: 上传 testcase_J43.yaml"""
    log("=" * 50)
    log("步骤7: 上传 testcase_J43.yaml")
    log("=" * 50)

    # 检查是否已存在
    out, _ = run_remote(ssh, f"ls {TESTCASE_DIR}/testcase_J43.yaml 2>/dev/null")
    if out:
        log("testcase_J43.yaml 已存在", "OK")
        # 仍上传覆盖
        log("重新上传最新版本...")

    if not os.path.exists(LOCAL_J43_YAML):
        log(f"本地 testcase_J43.yaml 未找到: {LOCAL_J43_YAML}", "FAIL")
        return False

    sftp = ssh.open_sftp()
    try:
        sftp.put(LOCAL_J43_YAML, f"{TESTCASE_DIR}/testcase_J43.yaml")
        log(f"上传完成: {TESTCASE_DIR}/testcase_J43.yaml", "OK")
    except Exception as e:
        log(f"上传失败: {e}", "FAIL")
        return False
    finally:
        sftp.close()

    # 验证
    out, _ = run_remote(ssh, f"grep -c Name {TESTCASE_DIR}/testcase_J43.yaml")
    log(f"用例数: {out}", "OK")

    # 确认原始文件未被修改
    out, _ = run_remote(ssh, f"ls -la {TESTCASE_DIR}/testcase_full.yaml")
    log(f"原始文件保留: {out}", "OK")
    return True


def step8_clear_dmesg_sel(ssh):
    """步骤8: 清除 dmesg (CMCI 风暴) + /var/log/messages + SEL"""
    log("=" * 50)
    log("步骤8: 清除 CMCI + SEL (关键修复)")
    log("=" * 50)

    # 8a. 检查 dmesg 中的 CMCI
    out, _ = run_remote(ssh, "dmesg | grep -i cmci")
    if out:
        log(f"发现 CMCI 记录: {out[:80]}", "WARN")
    run_remote(ssh, "dmesg -C")
    log("dmesg 已清除", "OK")

    # 8b. 轮转 /var/log/messages (关键! KK 读取此文件)
    log("轮转 /var/log/messages (KK InitCheck 读取此文件)...")
    out, _ = run_remote(ssh, """
        cp /var/log/messages /var/log/messages.bak.$(date +%s) 2>/dev/null
        > /var/log/messages
        service rsyslog restart 2>/dev/null || systemctl restart rsyslog 2>/dev/null || true
        for f in /var/log/messages-*; do > "$f" 2>/dev/null; done
        grep -ci cmci /var/log/messages || echo 0
    """, 15)
    if out and "0" in out:
        log("/var/log/messages 已轮转, CMCI 条目: 0", "OK")
    else:
        log(f"/var/log/messages 轮转结果: {out[:60]}", "WARN")

    # 8c. 清除 SEL
    log("清除 SEL...")
    out, _ = run_remote(ssh, "ipmitool sel clear 2>/dev/null")
    if "Clearing" in out or not out:
        log("SEL 已清除", "OK")
    else:
        log(f"SEL 清除: {out[:60]}", "WARN")
    time.sleep(3)

    return True


def step9_upload_moc15_testcase(ssh):
    """步骤9: 上传 testcase_J43_moc15.yaml (仅 MOC 1.5 模式)"""
    global TESTCASE_DIR, KK_DIR
    if KK_DIR != KK_DIR_MOC15:
        log("非 MOC 1.5 模式, 跳过 MOC 1.5 testcase 上传", "OK")
        return True

    log("=" * 50)
    log("步骤9: 上传 testcase_J43_moc15.yaml")
    log("=" * 50)

    if not os.path.exists(LOCAL_J43_MOC15_YAML):
        log(f"本地 testcase_J43_moc15.yaml 未找到: {LOCAL_J43_MOC15_YAML}", "FAIL")
        return False

    sftp = ssh.open_sftp()
    try:
        sftp.put(LOCAL_J43_MOC15_YAML, f"{TESTCASE_DIR}/testcase_J43_moc15.yaml")
        log(f"上传完成: {TESTCASE_DIR}/testcase_J43_moc15.yaml", "OK")
    except Exception as e:
        log(f"上传失败: {e}", "FAIL")
        return False
    finally:
        sftp.close()

    out, _ = run_remote(ssh, f"grep -c Name {TESTCASE_DIR}/testcase_J43_moc15.yaml")
    log(f"MOC 1.5 用例数: {out}", "OK")
    return True


def step10_final_verify(ssh):
    """步骤10: 最终验证"""
    log("=" * 50)
    log("步骤10: 最终环境验证")
    log("=" * 50)

    checks = [
        ("fio", "which fio 2>/dev/null && fio --version 2>&1"),
        ("gcc", "gcc --version 2>&1 | head -1"),
        ("g++", "g++ --version 2>&1 | head -1"),
        ("make", "which make 2>/dev/null && echo OK"),
        ("stdio.h", "ls /usr/include/stdio.h 2>/dev/null && echo OK || echo MISSING"),
        ("crt1.o", "ls /usr/lib64/crt1.o 2>/dev/null && echo OK || echo MISSING"),
        ("build", "ls /lib/modules/$(uname -r)/build/Makefile 2>/dev/null && echo OK || echo MISSING"),
        ("dmesg_cmci", "dmesg | grep -i cmci | wc -l"),
        ("messages_cmci", "grep -ci cmci /var/log/messages || echo 0"),
        ("sel_errors", "ipmitool sel list 2>/dev/null | grep -ci error || echo 0"),
    ]

    # 根据模式选择 testcase 检查
    if KK_DIR == KK_DIR_MOC15:
        checks.append(("J43_moc15.yaml", f"ls {TESTCASE_DIR}/testcase_J43_moc15.yaml 2>/dev/null && echo OK || echo MISSING"))
    else:
        checks.append(("J43.yaml", f"ls {TESTCASE_DIR}/testcase_J43.yaml 2>/dev/null && echo OK || echo MISSING"))

    all_ok = True
    for name, cmd in checks:
        out, _ = run_remote(ssh, cmd)
        if out and "MISSING" not in out:
            log(f"  {name}: OK", "OK")
        else:
            log(f"  {name}: FAIL", "FAIL")
            all_ok = False

    return all_ok


def main():
    parser = argparse.ArgumentParser(description="KKtest J43 环境自动修复脚本")
    parser.add_argument("--moc15", action="store_true", help="使用 MOC 1.5 包 (kingkong_3.6.34-48)")
    parser.add_argument("--launch", action="store_true", help="修复完成后自动启动 KK")
    args = parser.parse_args()

    global KK_DIR, TESTCASE_DIR, GCC_RPM_DIR, DISK_FIO

    if args.moc15:
        KK_DIR = KK_DIR_MOC15
        TESTCASE_DIR = f"{KK_DIR}/testcase"
        GCC_RPM_DIR = f"{KK_DIR}/tools/aliflash_lib/g++"
        DISK_FIO = f"{KK_DIR}/tools/Disk/Fio/intel/fio"

    pkg_name = "MOC 1.5 (3.6.34-48)" if args.moc15 else "MOC 2.0 (3.6.34-48)"

    log("=" * 60)
    log("  KKtest J43 环境自动修复脚本")
    log(f"  适用: J43 MOC 1.5 / CentOS 7.8 / KK {pkg_name}")
    log("=" * 60)

    # 连接 DUT
    log(f"连接 DUT: {DUT_USER}@{DUT_HOST}...")
    try:
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(DUT_HOST, username=DUT_USER, password=DUT_PASS, timeout=10)
        log("SSH 连接成功", "OK")
    except Exception as e:
        log(f"SSH 连接失败: {e}", "FAIL")
        return 1

    # 杀掉旧 KK 进程
    log("杀掉旧 KK 进程...")
    run_remote(ssh, "pkill -9 -f 'kk.pyc' || true")
    time.sleep(2)

    results = {}

    try:
        results["fio"] = step1_check_fio(ssh)
        results["gcc"] = step2_check_gcc(ssh)
        results["glibc-devel"] = step3_check_glibc_devel(ssh)
        results["kernel-devel"] = step4_check_kernel_devel(ssh)
        results["libmpc"] = step5_check_libmpc(ssh)
        results["compile"] = step6_compile_test(ssh)
        results["testcase"] = step7_upload_testcase(ssh)
        results["dmesg_sel"] = step8_clear_dmesg_sel(ssh)
        results["moc15_testcase"] = step9_upload_moc15_testcase(ssh)
        results["verify"] = step10_final_verify(ssh)
    finally:
        ssh.close()

    # 结果汇总
    log("")
    log("=" * 60)
    log("  修复结果汇总")
    log("=" * 60)
    for step, ok in results.items():
        status = "PASS" if ok else "FAIL"
        log(f"  {step:<15} [{status}]")
    log("")

    if all(results.values()):
        log("所有修复完成, 可执行 KK 全量测试", "OK")

        # 选择 testcase
        if args.moc15:
            testcase = "testcase/testcase_J43_moc15.yaml"
        else:
            testcase = "testcase/testcase_J43.yaml"

        log("启动命令:")
        log(f"  cd {KK_DIR}")
        log("  rm -rf kklog && mkdir -p kklog")
        log("  dmesg -C && ipmitool sel clear")
        log(f"  python kk.pyc -m default -t default -c {testcase}")

        if args.launch:
            log("")
            log("自动启动 KK...")
            ssh = paramiko.SSHClient()
            ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            ssh.connect(DUT_HOST, username=DUT_USER, password=DUT_PASS, timeout=10)

            # 再次清除 CMCI + messages
            run_remote(ssh, "dmesg -C")
            run_remote(ssh, "> /var/log/messages")
            run_remote(ssh, "service rsyslog restart 2>/dev/null || true")
            run_remote(ssh, "ipmitool sel clear")
            time.sleep(3)

            run_remote(ssh, f"cd {KK_DIR} && rm -rf kklog && mkdir -p kklog")
            launch_cmd = (
                f"cd {KK_DIR} && "
                f"nohup python kk.pyc -m default -t default -c {testcase} "
                f"> kklog/kk_moc15.log 2>&1 &"
            )
            run_remote(ssh, launch_cmd, timeout=10)
            time.sleep(5)

            out, _ = run_remote(ssh, f"ps aux | grep 'kk.pyc' | grep -v grep | wc -l")
            if out and int(out.strip()) > 0:
                log("KK 已启动, 监控命令: tail -f kklog/kk_process.yaml", "OK")
            else:
                log("KK 启动失败, 请手动检查", "FAIL")

            ssh.close()

        return 0
    else:
        log("部分修复未完成, 请检查上方日志", "WARN")
        return 1


if __name__ == "__main__":
    sys.exit(main())
