# DAC 链路验证测试报告

| 项目 | 内容 |
|------|------|
| 测试日期 | 2026-09-03 |
| 测试人员 | 测试平台自动出具 |
| 测试类型 | DAC 链路功能验证 |
| 测试结论 | **PASS** |

---

## 1. 测试环境

| 角色 | 配置 |
|------|------|
| DUT 型号 | J43.32 MOC 1.5 (Celestica) |
| CPU | Intel Atom C3958 @ 2.00GHz |
| 内核 | 3.10.0-1127.el7.x86_64 |
| 操作系统 | CentOS 7.8.2003 |
| DUT IP | 192.168.70.110 |

## 2. 被测网卡信息

| 项目 | 值 |
|------|-----|
| 网卡型号 | Mellanox ConnectX-4 Lx (MT27710) |
| PCI 地址 | 03:00.0 / 03:00.1 |
| 驱动 | mlx5_core 5.0-0 |
| 固件版本 | 14.21.2700 (CLS0000000001) |
| 端口 0 | enp3s0f0 — MAC: 00:e0:ec:f9:bf:53 |
| 端口 1 | enp3s0f1 — MAC: 00:e0:ec:f9:bf:54 |

## 3. 被测线缆

| 项目 | 值 |
|------|-----|
| 线缆类型 | 25G SFP28 无源 DAC (Direct Attach Copper) |
| 连接方式 | 本机两 SFP28 端口互连环回 (enp3s0f0 ↔ enp3s0f1) |

## 4. 测试步骤与结果

### 步骤 1: 网卡信息采集

**指令:**

```bash
lspci | grep -i "network\|ethernet"
```

**输出:**

```
03:00.0 Ethernet controller: Mellanox Technologies MT27710 Family [ConnectX-4 Lx]
03:00.1 Ethernet controller: Mellanox Technologies MT27710 Family [ConnectX-4 Lx]
06:00.0 Ethernet controller: Intel Corporation Ethernet Connection X553 Backplane (rev 11)
```

**验证:** 确认 DUT 配备 ConnectX-4 Lx 双口 25G 网卡, PCI 地址 03:00.0 / 03:00.1。✅

---

**指令:**

```bash
ethtool -i enp3s0f0
```

**输出:**

```
driver: mlx5_core
version: 5.0-0
firmware-version: 14.21.2700 (CLS0000000001)
bus-info: 0000:03:00.0
```

**验证:** 驱动 mlx5_core 5.0-0, 固件 14.21.2700。✅

---

### 步骤 2: 物理链路状态验证

**指令:**

```bash
ethtool enp3s0f0
```

**输出:**

```
Settings for enp3s0f0:
	Supported ports: [ Backplane ]
	Supported link modes:   1000baseKX/Full
	                        10000baseKR/Full
	                        25000baseCR/Full
	                        25000baseKR/Full
	                        25000baseSR/Full
	Supported FEC modes: None BaseR RS
	Advertised link modes:  1000baseKX/Full
	                        10000baseKR/Full
	                        25000baseCR/Full
	                        25000baseKR/Full
	                        25000baseSR/Full
	Advertised FEC modes: BaseR
	Speed: 25000Mb/s
	Duplex: Full
	Port: Direct Attach Copper
	Auto-negotiation: on
	Link detected: yes
```

---

**指令:**

```bash
ethtool enp3s0f1
```

**输出:**

```
Settings for enp3s0f1:
	Supported ports: [ Backplane ]
	Supported link modes:   1000baseKX/Full
	                        10000baseKR/Full
	                        25000baseCR/Full
	                        25000baseKR/Full
	                        25000baseSR/Full
	Supported FEC modes: None BaseR RS
	Advertised link modes:  1000baseKX/Full
	                        10000baseKR/Full
	                        25000baseCR/Full
	                        25000baseKR/Full
	                        25000baseSR/Full
	Advertised FEC modes: BaseR
	Speed: 25000Mb/s
	Duplex: Full
	Port: Direct Attach Copper
	Auto-negotiation: on
	Link detected: yes
```

**验证汇总:**

| 检查项 | enp3s0f0 | enp3s0f1 | 结果 |
|--------|----------|----------|------|
| 速率 | 25000Mb/s | 25000Mb/s | ✅ PASS |
| 双工 | Full | Full | ✅ PASS |
| 链路 | Link detected: yes | Link detected: yes | ✅ PASS |
| 端口类型 | Direct Attach Copper | Direct Attach Copper | ✅ PASS |
| 自动协商 | on | on | ✅ PASS |
| FEC | BaseR | BaseR | ✅ PASS |

---

### 步骤 3: 网卡内核日志确认

**指令:**

```bash
dmesg | grep -i "sfp\|25g\|cx4\|enp3s0" | tail -15
```

**输出:**

```
[  442.076257] mlx5_core 0000:03:00.0 enp3s0f0: Link up
[  442.082261] IPv6: ADDRCONF(NETDEV_UP): enp3s0f0: link is not ready
[  442.089401] IPv6: ADDRCONF(NETDEV_CHANGE): enp3s0f0: link becomes ready
[  445.924952] mlx5_core 0000:03:00.1 enp3s0f1: Link up
[  445.930677] IPv6: ADDRCONF(NETDEV_UP): enp3s0f1: link is not ready
[  445.937760] IPv6: ADDRCONF(NETDEV_CHANGE): enp3s0f1: link becomes ready
```

**验证:** 内核日志确认 enp3s0f0 和 enp3s0f1 均 Link up, 链路就绪。✅

---

### 步骤 4: 配置环回 IP

**指令:**

```bash
ip addr flush dev enp3s0f0
ip addr flush dev enp3s0f1
ip addr add 10.0.0.1/24 dev enp3s0f0
ip addr add 10.0.0.2/24 dev enp3s0f1
```

**输出:** 无报错, IP 配置成功。

**验证:** enp3s0f0 绑定 10.0.0.1/24, enp3s0f1 绑定 10.0.0.2/24, 用于环回测试。✅

---

### 步骤 5: iperf3 带宽测试

**指令 (启动服务端):**

```bash
iperf3 -s -B 10.0.0.1 -D
```

**输出:** 服务端以后台模式启动, 监听 10.0.0.1:5201。

---

**指令 (执行带宽测试, 10 秒):**

```bash
iperf3 -c 10.0.0.1 -B 10.0.0.2 -t 10 -P 1
```

**输出:**

```
Connecting to host 10.0.0.1, port 5201
[  4] local 10.0.0.2 port 35407 connected to 10.0.0.1 port 5201
[ ID] Interval           Transfer     Bandwidth       Retr  Cwnd
[  4]   0.00-1.00   sec  1.87 GBytes  16.1 Gbits/sec    0    895 KBytes
[  4]   1.00-2.00   sec  1.67 GBytes  14.3 Gbits/sec    0    895 KBytes
[  4]   2.00-3.00   sec  1.68 GBytes  14.4 Gbits/sec    0    895 KBytes
[  4]   3.00-4.00   sec  1.68 GBytes  14.4 Gbits/sec    0    895 KBytes
[  4]   4.00-5.00   sec  1.68 GBytes  14.4 Gbits/sec    0    895 KBytes
[  4]   5.00-6.00   sec  1.68 GBytes  14.4 Gbits/sec    0    895 KBytes
[  4]   6.00-7.00   sec  1.68 GBytes  14.4 Gbits/sec    0    895 KBytes
[  4]   7.00-8.00   sec  1.68 GBytes  14.4 Gbits/sec    0    895 KBytes
[  4]   8.00-9.00   sec  1.68 GBytes  14.4 Gbits/sec    0    895 KBytes
[  4]   9.00-10.00  sec  1.68 GBytes  14.4 Gbits/sec    0    895 KBytes
- - - - - - - - - - - - - - - - - - - - - - - - -
[ ID] Interval           Transfer     Bandwidth       Retr
[  4]   0.00-10.00  sec  17.0 GBytes  14.6 Gbits/sec    0             sender
[  4]   0.00-10.00  sec  17.0 GBytes  14.6 Gbits/sec                  receiver

iperf Done.
```

**验证汇总:**

| 测试项 | 值 | 结果 |
|--------|-----|------|
| 吞吐量 (sender) | 14.6 Gbits/sec | ✅ PASS |
| 吞吐量 (receiver) | 14.6 Gbits/sec | ✅ PASS |
| 总传输量 | 17.0 GBytes | ✅ PASS |
| 重传次数 | 0 | ✅ PASS |
| 测试时长 | 10 秒 | ✅ PASS |
| 带宽稳定性 | 14.3~16.1 Gbits/sec 波动 | ✅ PASS |

---

### 步骤 6: 清理测试环境

**指令:**

```bash
killall iperf3
ip addr del 10.0.0.1/24 dev enp3s0f0
ip addr del 10.0.0.2/24 dev enp3s0f1
```

**输出:** 无报错, 环境清理完成。✅

---

## 5. 综合结论

| 维度 | 结论 |
|------|------|
| 物理层 | ✅ DAC 链路正常, 25G 速率协商成功, Link UP |
| 数据层 | ✅ TCP 吞吐 14.6Gbps, 0 重传, 10 秒传输 17GB 稳定 |
| 功能性 | ✅ DAC 线缆功能正常, 可投入业务使用 |

**DAC 链路验证通过。**

---

*报告由 kunlun 测试平台自动生成*
