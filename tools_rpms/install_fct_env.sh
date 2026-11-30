#!/bin/bash
# FCT 测试环境一键安装脚本（DUT 上执行）
#
# 用法:
#   bash install_fct_env.sh                     # 从 /tmp/fct_env/ 安装
#   bash install_fct_env.sh --tarball /path     # 从指定 tarball 安装
#   bash install_fct_env.sh --verify-only       # 仅校验，不安装
#   bash install_fct_env.sh --check             # 仅检查工具是否已安装
#
# 流程: 解压 → MD5 校验 → 跳过 DUT 已有工具 → rpm -ivh → 验证
#
# 保护策略(重要):
#   - DUT 上已安装的包(任意版本) → 直接跳过, 不安装其他版本, 不覆盖 DUT 原有工具
#   - 包未安装但工具二进制已存在(其它来源安装) → 直接跳过, 保留现有工具
#   - 只对完全缺失的包执行安装
#
# 前提:
#   - DUT 上有 tar, yum
#   - tarball 包含 *.rpm 和 md5sum.txt

set -e

# ==================== 配置 ====================
REMOTE_DIR="/tmp/fct_env"
TARBALL_DEFAULT="/tmp/fct_env.tar.gz"

# ==================== 参数解析 ====================
TARBALL="$TARBALL_DEFAULT"
VERIFY_ONLY=false
CHECK_ONLY=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --tarball)   TARBALL="$2"; shift 2 ;;
        --verify-only) VERIFY_ONLY=true; shift ;;
        --check)     CHECK_ONLY=true; shift ;;
        -h|--help)
            echo "用法: $0 [--tarball <path>] [--verify-only] [--check]"
            exit 0
            ;;
        *) echo "未知参数: $1"; exit 1 ;;
    esac
done

# ==================== 工具函数 ====================
log_info()  { echo "[INFO]  $*"; }
log_ok()    { echo "[OK]    $*"; }
log_fail()  { echo "[FAIL]  $*"; }
log_warn()  { echo "[WARN]  $*"; }

# 必需工具列表（命令名）
MOC20_TOOLS="ipmitool dmidecode lspci lsscsi smartctl fio iperf3 lsusb i2cdetect ifconfig dmesg"
MOC15_TOOLS="ipmitool lspci iperf3 dmesg"

# ==================== 检查模式 ====================
if $CHECK_ONLY; then
    echo "=== FCT 工具检查 ==="
    ALL_OK=true
    for cmd in $MOC20_TOOLS; do
        if which "$cmd" >/dev/null 2>&1; then
            # 获取版本
            ver=$($cmd --version 2>&1 | head -1 || echo "unknown")
            log_ok "$cmd ($ver)"
        else
            log_fail "$cmd (未安装)"
            ALL_OK=false
        fi
    done
    if $ALL_OK; then
        echo -e "\n所有 FCT 工具已就绪"
        exit 0
    else
        echo -e "\n部分工具缺失，请执行安装"
        exit 1
    fi
fi

# ==================== 解压 ====================
echo "=== FCT 环境安装 ==="

if [ ! -f "$TARBALL" ]; then
    log_fail "tarball 不存在: $TARBALL"
    echo "请先上传 tarball 到 DUT"
    exit 1
fi

log_info "解压 $TARBALL ..."
rm -rf "$REMOTE_DIR"
mkdir -p "$REMOTE_DIR"
tar xzf "$TARBALL" -C "$REMOTE_DIR"
log_ok "解压完成"

# ==================== MD5 校验 ====================
echo ""
echo "=== MD5 校验 ==="

if [ ! -f "$REMOTE_DIR/md5sum.txt" ]; then
    log_warn "md5sum.txt 不存在，跳过校验"
else
    cd "$REMOTE_DIR"
    if md5sum -c md5sum.txt 2>&1 | grep -qE "FAILED|打开或读取失败|校验失败"; then
        log_fail "MD5 校验失败!"
        md5sum -c md5sum.txt 2>&1 | grep -E "FAILED|打开或读取失败|校验失败"
        echo ""
        echo "校验失败，中止安装"
        rm -rf "$REMOTE_DIR"
        exit 1
    else
        log_ok "MD5 校验全部通过"
    fi
fi

# ==================== 仅校验模式 ====================
if $VERIFY_ONLY; then
    echo ""
    echo "仅校验模式，跳过安装"
    rm -rf "$REMOTE_DIR"
    exit 0
fi

# ==================== 安装 ====================
echo ""
echo "=== 安装 RPM 包 ==="

cd "$REMOTE_DIR"

# 统计 RPM 数量
rpm_count=$(ls *.rpm 2>/dev/null | wc -l)
log_info "共 $rpm_count 个 RPM 包"

# ---------------- 保护过滤: 已有工具/已装包一律跳过, 绝不替换 ----------------
set +e
log_info "检查 DUT 已有工具/已安装包 ..."
INSTALL_RPMS=""
SKIP_COUNT=0
for rpm_file in *.rpm; do
    [ -e "$rpm_file" ] || continue
    pkg_name=$(rpm -qp --qf '%{NAME}' "$rpm_file" 2>/dev/null || true)
    [ -z "$pkg_name" ] && continue

    # 包已安装(任意版本) → 保留 DUT 原有版本
    if rpm -q "$pkg_name" >/dev/null 2>&1; then
        inst_ver=$(rpm -q --qf '%{VERSION}-%{RELEASE}\n' "$pkg_name" 2>/dev/null | paste -sd+ -)
        log_ok "跳过 $pkg_name: DUT 已安装 $inst_ver (不替换)"
        SKIP_COUNT=$((SKIP_COUNT + 1))
        continue
    fi

    # 包未安装但其二进制工具已存在 → 保留现有工具, 不装其他版本
    bin_conflict=""
    for b in $(rpm -qlp "$rpm_file" 2>/dev/null | grep -E '^/usr/(s?bin/|local/s?bin/)'); do
        if [ -e "$b" ]; then
            bin_conflict="$b"
            break
        fi
    done
    if [ -n "$bin_conflict" ]; then
        log_ok "跳过 $pkg_name: 工具已存在 $bin_conflict (不安装其他版本)"
        SKIP_COUNT=$((SKIP_COUNT + 1))
        continue
    fi

    INSTALL_RPMS="$INSTALL_RPMS $rpm_file"
done

if [ -z "$INSTALL_RPMS" ]; then
    log_ok "所有包均无需安装 (共跳过 $SKIP_COUNT 个)"
else
    # 执行安装: 仅安装完全缺失的包（rpm -ivh, 不依赖 yum 仓库）
    new_count=$(echo $INSTALL_RPMS | wc -w)
    log_info "执行 rpm -ivh (安装 $new_count 个, 跳过 $SKIP_COUNT 个) ..."
    if rpm -ivh --force $INSTALL_RPMS 2>&1; then
        log_ok "rpm -ivh 完成"
    else
        log_fail "rpm -ivh 失败(依赖问题), 尝试 --nodeps ..."
        if rpm -ivh --nodeps --force $INSTALL_RPMS 2>&1; then
            log_ok "rpm -ivh --nodeps 完成"
        else
            log_fail "rpm -ivh --nodeps 也失败, 逐个安装..."
            FAIL_COUNT=0
            for rpm in $INSTALL_RPMS; do
                if rpm -ivh --nodeps --force "$rpm" 2>&1; then
                    log_ok "  $rpm"
                else
                    log_fail "  $rpm"
                    FAIL_COUNT=$((FAIL_COUNT + 1))
                fi
            done
            if [ $FAIL_COUNT -gt 0 ]; then
                log_warn "$FAIL_COUNT 个 RPM 安装失败"
            fi
        fi
    fi
fi

# ==================== 验证 ====================
echo ""
echo "=== 安装验证 ==="

ALL_OK=true
for cmd in $MOC20_TOOLS; do
    if which "$cmd" >/dev/null 2>&1; then
        log_ok "$cmd"
    else
        log_fail "$cmd (安装失败)"
        ALL_OK=false
    fi
done

# ==================== 清理 ====================
echo ""
log_info "清理临时文件 ..."
rm -rf "$REMOTE_DIR"
rm -f "$TARBALL_DEFAULT"

# ==================== 结果 ====================
echo ""
if $ALL_OK; then
    echo "=========================================="
    echo "  FCT 环境安装成功"
    echo "=========================================="
    exit 0
else
    echo "=========================================="
    echo "  FCT 环境安装部分失败"
    echo "  请检查上述 FAIL 项"
    echo "=========================================="
    exit 1
fi
