#!/usr/bin/env python3
"""FCT 测试环境 RPM 下载器

用法:
    python tools_rpms/download_rpms.py                    # 下载到 tools_rpms/cache/
    python tools_rpms/download_rpms.py --dest /path       # 指定目标目录
    python tools_rpms/download_rpms.py --list             # 仅列出 RPM 清单
    python tools_rpms/download_rpms.py --force            # 强制重新下载全部

特性:
    - 本地缓存: 已下载的 RPM 不重复下载（断网保护）
    - 自动重试: 下载失败自动重试 3 次
    - MD5 校验: 下载后计算 MD5，打包时生成 md5sum.txt
    - 双镜像: 优先 aliyun，失败回退 vault.centos.org
"""
import os
import sys
import hashlib
import tarfile
import time
from pathlib import Path

try:
    import yaml
except ImportError:
    print("[ERROR] 需要 pyyaml: pip install pyyaml")
    sys.exit(1)

try:
    import requests
except ImportError:
    print("[ERROR] 需要 requests: pip install requests")
    sys.exit(1)

BASE_DIR = Path(__file__).resolve().parent.parent
LIST_FILE = Path(__file__).resolve().parent / "fct_env_list.yaml"
DEFAULT_CACHE_DIR = Path(__file__).resolve().parent / "cache"


def load_package_list():
    """加载 RPM 清单"""
    with open(LIST_FILE, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_filename(pkg):
    """构建 RPM 文件名"""
    return f"{pkg['name']}-{pkg['version']}-{pkg['release']}.{pkg['arch']}.rpm"


def build_url(pkg, mirror_base):
    """构建下载 URL"""
    return f"{mirror_base}/{build_filename(pkg)}"


def md5_of_file(filepath):
    """计算文件 MD5"""
    h = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def download_file(url, dest, timeout=30, max_retries=3):
    """下载文件，支持重试"""
    for attempt in range(max_retries):
        try:
            resp = requests.get(url, timeout=timeout, stream=True)
            if resp.status_code == 200:
                with open(dest, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=8192):
                        f.write(chunk)
                return True, ""
            else:
                last_err = f"HTTP {resp.status_code}"
        except requests.exceptions.ConnectionError as e:
            last_err = f"连接失败: {e}"
        except requests.exceptions.Timeout:
            last_err = "超时"
        except Exception as e:
            last_err = str(e)

        if attempt < max_retries - 1:
            time.sleep(2 * (attempt + 1))

    return False, last_err


def generate_md5sum(cache_dir):
    """生成 md5sum.txt"""
    md5_path = cache_dir / "md5sum.txt"
    lines = []
    for rpm_file in sorted(cache_dir.glob("*.rpm")):
        md5 = md5_of_file(rpm_file)
        lines.append(f"{md5}  {rpm_file.name}")
    with open(md5_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write("\n".join(lines) + "\n")
    return md5_path


def create_tarball(cache_dir, dest_dir):
    """打包 RPM 为 tarball（含 md5sum.txt + install_fct_env.sh）"""
    tarball_path = dest_dir / "fct-env.tar.gz"
    install_script = cache_dir.parent / "install_fct_env.sh"
    with tarfile.open(tarball_path, "w:gz") as tar:
        for rpm_file in sorted(cache_dir.glob("*.rpm")):
            tar.add(rpm_file, arcname=rpm_file.name)
        md5_path = cache_dir / "md5sum.txt"
        if md5_path.exists():
            tar.add(md5_path, arcname="md5sum.txt")
        if install_script.exists():
            tar.add(install_script, arcname="install_fct_env.sh")
    return tarball_path


def download_rpms(dest_dir=None, force=False):
    """下载 RPM 到缓存目录，返回结果 dict"""
    config = load_package_list()
    mirror = config.get("mirror", {})
    base_url = mirror.get("base_url", "")
    fallback_url = mirror.get("fallback_url", "")
    timeout = mirror.get("timeout", 30)
    packages = config.get("packages", [])

    dest = Path(dest_dir) if dest_dir else DEFAULT_CACHE_DIR
    dest.mkdir(parents=True, exist_ok=True)

    downloaded = []
    skipped = []
    failed = []

    print(f"[下载] RPM 缓存目录: {dest}")
    print(f"[下载] 主镜像: {base_url}")
    print(f"[下载] 备用镜像: {fallback_url}")
    print(f"[下载] 共 {len(packages)} 个 RPM 包\n")

    for pkg in packages:
        filename = build_filename(pkg)
        cached_file = dest / filename

        # 本地包: 不从镜像下载，仅校验 cache 中是否存在
        if pkg.get("local"):
            if cached_file.exists() and not force:
                skipped.append(filename)
                print(f"  [本地] {filename}")
            else:
                print(f"  [FAIL] {filename}: 本地包缺失，请将 RPM 放入 {dest}")
                failed.append((filename, "本地 RPM 不在 cache 目录"))
            continue

        # 已有缓存 → 跳过（除非 force）
        if cached_file.exists() and not force:
            skipped.append(filename)
            print(f"  [缓存] {filename}")
            continue

        # 尝试主镜像
        url = build_url(pkg, base_url)
        print(f"  [下载] {filename} ... ", end="", flush=True)
        ok, err = download_file(url, cached_file, timeout=timeout)

        # 主镜像失败 → 尝试备用
        if not ok and fallback_url:
            url = build_url(pkg, fallback_url)
            ok, err = download_file(url, cached_file, timeout=timeout)

        if ok:
            size_kb = cached_file.stat().st_size / 1024
            print(f"OK ({size_kb:.1f} KB)")
            downloaded.append(filename)
        else:
            print(f"FAIL: {err}")
            failed.append((filename, err))
            # 清理不完整文件
            if cached_file.exists():
                cached_file.unlink()

    # 生成 md5sum.txt
    if downloaded or skipped:
        print(f"\n[校验] 生成 md5sum.txt ...")
        generate_md5sum(dest)

    # 打包 tarball
    tarball = None
    total_rpms = len(list(dest.glob("*.rpm")))
    if total_rpms > 0:
        print(f"[打包] fct-env.tar.gz ({total_rpms} 个 RPM) ...")
        tarball = create_tarball(dest, dest.parent)
        size_mb = tarball.stat().st_size / 1024 / 1024
        print(f"[打包] 完成: {tarball} ({size_mb:.2f} MB)")

    # 汇总
    print(f"\n{'='*50}")
    print(f"  已下载: {len(downloaded)}")
    print(f"  已缓存: {len(skipped)}")
    print(f"  失败:   {len(failed)}")
    if failed:
        print(f"  失败列表:")
        for name, err in failed:
            print(f"    - {name}: {err}")
    print(f"{'='*50}")

    return {
        "downloaded": downloaded,
        "skipped": skipped,
        "failed": failed,
        "cache_dir": str(dest),
        "tarball": str(tarball) if tarball else None,
    }


def list_packages():
    """列出 RPM 清单"""
    config = load_package_list()
    packages = config.get("packages", [])

    print(f"{'包名':<20s} {'版本':<12s} {'说明':<30s} {'用途'}")
    print("-" * 80)
    for pkg in packages:
        filename = build_filename(pkg)
        required = ", ".join(pkg.get("required_by", []))
        print(f"{pkg['name']:<20s} {pkg['version']:<12s} {pkg.get('description', ''):<30s} {required}")
    print(f"\n共 {len(packages)} 个 RPM 包")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="FCT 测试环境 RPM 下载器")
    parser.add_argument("--dest", default=None, help="目标目录 (默认: tools_rpms/cache/)")
    parser.add_argument("--list", action="store_true", help="仅列出 RPM 清单")
    parser.add_argument("--force", action="store_true", help="强制重新下载全部")
    args = parser.parse_args()

    if args.list:
        list_packages()
        return

    result = download_rpms(dest_dir=args.dest, force=args.force)
    sys.exit(0 if not result["failed"] else 1)


if __name__ == "__main__":
    main()
