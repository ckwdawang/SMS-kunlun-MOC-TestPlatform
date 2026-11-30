#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
DAC 铜缆批量验证测试脚本 (Python 2.7 / 3.x 兼容)
用途: 逐条验证 SFP28 DAC 铜缆, 自动检测端口、配 IP、iperf3 带宽测试
日志: /home/dac_test/logs/<时间戳>_dac_verify.log
"""
import os, sys, time, subprocess, re, datetime

# ==================== 配置 ====================
TEST_DURATION = 10          # iperf3 测试时长 (秒)
THRESHOLD_GBPS = 10.0       # 带宽阈值 (Gbps), 低于此值判 FAIL
IP_BASE = "10.0"            # 环回 IP 段, 自动分配 10.0.1.1/10.0.1.2 ...
SUBNET = 24
IPERF_PORT = 5201
LOG_DIR = "/home/dac_test/logs"
# ==============================================


def log(fp, msg):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = "[%s] %s" % (ts, msg)
    print(line)
    fp.write(line + "\n")
    fp.flush()


def run_cmd(cmd, timeout=30):
    """执行命令, 返回 (returncode, stdout, stderr)"""
    try:
        p = os.popen(cmd)
        out = p.read()
        rc = p.close()
        # os.popen.close() 返回 (exitcode << 8) 或 None
        if rc is None:
            rc = 0
        else:
            rc = rc >> 8
        return rc, out, ""
    except Exception as e:
        return -1, "", str(e)


def find_cx4_ports():
    """查找所有 ConnectX-4 Lx 端口 (通过 lspci + sysfs 驱动匹配, 不依赖 ethtool Speed)"""
    # 1. 确认 DUT 有 ConnectX-4 NIC
    rc, lspci_out, _ = run_cmd("lspci | grep -i 'ConnectX-4'")
    if rc != 0 or not lspci_out.strip():
        return []

    # 2. 收集 ConnectX-4 的 PCI ID 列表 (统一补 0000: 前缀与 sysfs 对齐)
    pci_ids = set()
    for line in lspci_out.strip().splitlines():
        parts = line.strip().split()
        if parts:
            raw_id = parts[0].rstrip(":")
            # lspci 输出 03:00.0, sysfs 输出 0000:03:00.0 → 统一补前缀
            if raw_id.count(":") == 1:
                raw_id = "0000:" + raw_id
            pci_ids.add(raw_id)

    # 3. 遍历网络接口, 通过 sysfs device 链接匹配 PCI ID
    rc, net_out, _ = run_cmd("ls /sys/class/net/ 2>/dev/null")
    if rc != 0:
        return []

    ports = []
    for intf in net_out.split():
        intf = intf.strip()
        if not intf or intf == "lo":
            continue
        # 读取 /sys/class/net/<intf>/device 链接, 提取 PCI ID
        rc2, link_out, _ = run_cmd("readlink /sys/class/net/%s/device 2>/dev/null" % intf)
        if rc2 != 0 or not link_out.strip():
            continue
        # 链接格式: ../../0000:03:00.0 → 提取 0000:03:00.0
        detected_pci = link_out.strip().split("/")[-1]
        if detected_pci in pci_ids:
            # 4. 确认驱动为 mlx5_core (ConnectX-4)
            rc3, drv_out, _ = run_cmd("cat /sys/class/net/%s/device/driver/module 2>/dev/null | head -1" % intf)
            # 备选: 直接通过 ethtool -i 检查
            rc4, ethtool_i, _ = run_cmd("ethtool -i %s 2>/dev/null | grep driver" % intf)
            if "mlx5_core" in ethtool_i:
                # 5. 尝试确保端口 UP
                state_file = "/sys/class/net/%s/operstate" % intf
                rc5, state, _ = run_cmd("cat %s 2>/dev/null" % state_file)
                if state.strip() != "up":
                    run_cmd("ip link set %s up" % intf, timeout=10)
                    time.sleep(2)
                ports.append(intf)

    return sorted(ports)


def pair_ports(ports):
    """将端口两两配对"""
    pairs = []
    for i in range(0, len(ports) - 1, 2):
        pairs.append((ports[i], ports[i + 1]))
    return pairs


def test_dac(fp, port_a, port_b, subnet_idx, test_id):
    """测试一对 DAC 链路"""
    ip_a = "%s.%d.1" % (IP_BASE, subnet_idx)
    ip_b = "%s.%d.2" % (IP_BASE, subnet_idx)
    label = "[%s] %s <-> %s" % (test_id, port_a, port_b)
    results = {"port_a": port_a, "port_b": port_b, "ip_a": ip_a, "ip_b": ip_b}

    log(fp, "=" * 60)
    log(fp, "%s 开始测试" % label)
    log(fp, "=" * 60)

    # --- 1. 物理链路检查 ---
    log(fp, "")
    log(fp, ">>> 步骤 1: 物理链路检查")

    all_pass = True
    for port in [port_a, port_b]:
        rc, out, err = run_cmd("ethtool %s 2>&1" % port)
        if rc != 0:
            log(fp, "  %s: ethtool 失败 - %s" % (port, err))
            all_pass = False
            continue

        info = {}
        for line in out.splitlines():
            line = line.strip()
            if "Speed:" in line:
                info["speed"] = line.split(":", 1)[1].strip()
            if "Duplex:" in line:
                info["duplex"] = line.split(":", 1)[1].strip()
            if "Link detected:" in line:
                info["link"] = line.split(":", 1)[1].strip()
            if "Port:" in line:
                info["port_type"] = line.split(":", 1)[1].strip()

        speed_ok = info.get("speed", "") == "25000Mb/s"
        link_ok = info.get("link", "") == "yes"
        port_ok = "Direct Attach Copper" in info.get("port_type", "")

        log(fp, "  %s: Speed=%s, Duplex=%s, Link=%s, Port=%s" % (
            port, info.get("speed", "N/A"), info.get("duplex", "N/A"),
            info.get("link", "N/A"), info.get("port_type", "N/A")))
        log(fp, "  %s: %s" % (port, "PASS" if (speed_ok and link_ok and port_ok) else "FAIL"))
        if not (speed_ok and link_ok and port_ok):
            all_pass = False

    results["link_check"] = "PASS" if all_pass else "FAIL"

    # --- 2. 内核日志 ---
    log(fp, "")
    log(fp, ">>> 步骤 2: 内核日志 (link up)")
    rc, out, _ = run_cmd("dmesg | grep -i '%s\\|%s' | grep -i 'link up' | tail -4" % (port_a, port_b))
    if out.strip():
        for line in out.strip().splitlines():
            log(fp, "  %s" % line.strip())
    else:
        log(fp, "  (无相关 link up 日志)")

    # --- 3. 配置环回 IP ---
    log(fp, "")
    log(fp, ">>> 步骤 3: 配置环回 IP")
    for port in [port_a, port_b]:
        run_cmd("ip addr flush dev %s 2>/dev/null" % port)
    run_cmd("ip addr add %s/%d dev %s" % (ip_a, SUBNET, port_a))
    run_cmd("ip addr add %s/%d dev %s" % (ip_b, SUBNET, port_b))
    time.sleep(1)

    rc, out, _ = run_cmd("ip addr show %s | grep 'inet '" % port_a)
    log(fp, "  %s: %s" % (port_a, out.strip()))
    rc, out, _ = run_cmd("ip addr show %s | grep 'inet '" % port_b)
    log(fp, "  %s: %s" % (port_b, out.strip()))

    # --- 4. Ping 测试 ---
    log(fp, "")
    log(fp, ">>> 步骤 4: Ping 测试 (备注: 同机环回 rp_filter 会导致丢包)")
    rc, out, _ = run_cmd("ping -c 3 -I %s %s 2>&1" % (port_a, ip_b))
    for line in out.strip().splitlines():
        log(fp, "  %s" % line)
    ping_ok = "0% packet loss" in out
    ping_100 = "100% packet loss" in out
    if ping_ok:
        log(fp, "  Ping 结果: PASS (0% loss)")
    elif ping_100:
        log(fp, "  Ping 结果: WARN (100% loss, 同机环回 rp_filter 导致, 不影响数据面)")
    else:
        log(fp, "  Ping 结果: WARN (部分丢包)")

    # --- 5. iperf3 带宽测试 ---
    log(fp, "")
    log(fp, ">>> 步骤 5: iperf3 带宽测试 (%d 秒)" % TEST_DURATION)

    run_cmd("killall iperf3 2>/dev/null", timeout=5)
    time.sleep(0.5)

    run_cmd("iperf3 -s -B %s -D -p %d 2>&1" % (ip_a, IPERF_PORT), timeout=5)
    time.sleep(1)

    rc, out, err = run_cmd("iperf3 -c %s -B %s -t %d -P 1 -p %d 2>&1" % (
        ip_a, ip_b, TEST_DURATION, IPERF_PORT), timeout=TEST_DURATION + 15)
    full_out = out + err

    for line in full_out.strip().splitlines():
        log(fp, "  %s" % line)

    # 解析带宽 (汇总行 - sender)
    bandwidth = 0.0
    retrans = 0
    transfer = ""
    for line in full_out.splitlines():
        m = re.search(r"(\d+\.?\d*)\s+[GMK]Bytes\s+(\d+\.?\d*)\s+Gbits/sec\s+(\d+)\s+sender", line)
        if m:
            transfer = "%s GBytes" % m.group(1)
            bandwidth = float(m.group(2))
            retrans = int(m.group(3))
            break

    bw_ok = bandwidth >= THRESHOLD_GBPS
    log(fp, "")
    log(fp, "  带宽: %.1f Gbits/sec %s (阈值: %.1f Gbps)" % (
        bandwidth, "PASS" if bw_ok else "FAIL", THRESHOLD_GBPS))
    log(fp, "  传输量: %s" % transfer)
    log(fp, "  重传次数: %d" % retrans)

    results["bandwidth"] = bandwidth
    results["bandwidth_check"] = "PASS" if bw_ok else "FAIL"
    results["retrans"] = retrans

    # --- 6. 清理 ---
    log(fp, "")
    log(fp, ">>> 步骤 6: 清理测试环境")
    run_cmd("killall iperf3 2>/dev/null", timeout=5)
    run_cmd("ip addr del %s/%d dev %s 2>/dev/null" % (ip_a, SUBNET, port_a))
    run_cmd("ip addr del %s/%d dev %s 2>/dev/null" % (ip_b, SUBNET, port_b))
    log(fp, "  清理完成")

    # --- 综合判定 ---
    cable_pass = (results["link_check"] == "PASS" and results["bandwidth_check"] == "PASS")
    results["result"] = "PASS" if cable_pass else "FAIL"

    log(fp, "")
    log(fp, ">>> %s 结果: %s" % (label, results["result"]))
    log(fp, "=" * 60)
    log(fp, "")

    return results


def main():
    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR)

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = os.path.join(LOG_DIR, "%s_dac_verify.log" % stamp)

    with open(log_path, "w") as fp:
        log(fp, "=" * 60)
        log(fp, "DAC 铜缆批量验证测试")
        log(fp, "测试时间: %s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        log(fp, "日志路径: %s" % log_path)
        log(fp, "带宽阈值: %.1f Gbps" % THRESHOLD_GBPS)
        log(fp, "测试时长: %d 秒/条" % TEST_DURATION)
        log(fp, "=" * 60)
        log(fp, "")

        # --- 环境检查 ---
        log(fp, ">>> 环境检查")
        rc, out, _ = run_cmd("hostname")
        log(fp, "  主机名: %s" % out.strip())
        rc, out, _ = run_cmd("uname -r")
        log(fp, "  内核: %s" % out.strip())
        rc, out, _ = run_cmd("lspci | grep -i 'ConnectX-4'")
        log(fp, "  网卡: %s" % (out.strip() or "未发现 ConnectX-4"))
        log(fp, "")

        # --- 查找端口 ---
        log(fp, ">>> 检测 SFP28 端口")
        ports = find_cx4_ports()
        if not ports:
            # --- 恢复尝试: 诊断 + 强制恢复 ---
            log(fp, "  首次检测未发现端口, 尝试恢复...")
            log(fp, "")
            log(fp, "  [诊断] 所有网络接口状态:")
            rc, all_net, _ = run_cmd("ls /sys/class/net/")
            for intf in all_net.split():
                intf = intf.strip()
                if not intf or intf == "lo":
                    continue
                rc_s, state, _ = run_cmd("cat /sys/class/net/%s/operstate 2>/dev/null" % intf)
                rc_d, drv, _ = run_cmd("ethtool -i %s 2>/dev/null | grep driver" % intf)
                log(fp, "    %s: state=%s, %s" % (intf, state.strip(), drv.strip()))

            log(fp, "")
            log(fp, "  [恢复] 尝试 up 所有非 lo 接口...")
            for intf in all_net.split():
                intf = intf.strip()
                if not intf or intf == "lo":
                    continue
                run_cmd("ip link set %s up" % intf, timeout=10)
            time.sleep(3)

            log(fp, "  [恢复] 重新检测...")
            ports = find_cx4_ports()

            if not ports:
                log(fp, "  恢复失败, 未发现可用端口")
                log(fp, "")
                log(fp, "FINAL RESULT: FAIL (无可用端口)")
                return
            else:
                log(fp, "  恢复成功, 发现 %d 个端口" % len(ports))

        log(fp, "  发现 %d 个 25G 端口: %s" % (len(ports), ", ".join(ports)))
        pairs = pair_ports(ports)
        if not pairs:
            log(fp, "  端口数不足, 无法配对, 测试终止")
            log(fp, "")
            log(fp, "FINAL RESULT: FAIL (端口不足)")
            return

        log(fp, "  配对 %d 组 DAC:" % len(pairs))
        for i, (a, b) in enumerate(pairs, 1):
            log(fp, "    第 %d 条: %s <-> %s" % (i, a, b))
        log(fp, "")

        # --- 逐条测试 ---
        all_results = []
        for idx, (port_a, port_b) in enumerate(pairs, 1):
            result = test_dac(fp, port_a, port_b, idx, idx)
            all_results.append(result)

        # --- 汇总 ---
        log(fp, "")
        log(fp, "=" * 60)
        log(fp, "测试汇总")
        log(fp, "=" * 60)
        log(fp, "")
        log(fp, "%-6s %-14s %-14s %-12s %-6s %-6s" % ("序号", "端口A", "端口B", "带宽(Gbps)", "重传", "结果"))
        log(fp, "-" * 60)
        for i, r in enumerate(all_results, 1):
            log(fp, "%-6d %-14s %-14s %-12.1f %-6d %-6s" % (
                i, r["port_a"], r["port_b"], r["bandwidth"], r["retrans"], r["result"]))
        log(fp, "-" * 60)

        total = len(all_results)
        passed = sum(1 for r in all_results if r["result"] == "PASS")
        failed = total - passed
        overall = "PASS" if failed == 0 else "FAIL"

        log(fp, "")
        log(fp, "总计: %d 条  |  PASS: %d 条  |  FAIL: %d 条" % (total, passed, failed))
        log(fp, "")
        log(fp, "FINAL RESULT: %s" % overall)
        log(fp, "")

    print("\n日志已保存: %s" % log_path)


if __name__ == "__main__":
    main()
