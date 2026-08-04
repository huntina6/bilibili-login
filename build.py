#!/usr/bin/env python3
"""
跨平台打包脚本 (PyInstaller)
生成独立可执行文件到 dist/ 目录:
  Windows: dist/bilibili-login.exe
  Linux:   dist/bilibili-login
  macOS:   dist/bilibili-login

用法:
  python build.py            # 常规打包
  python build.py --clean    # 清理上次构建产物

说明:
  - 可执行文件自带 Python 与全部依赖，无需安装 Python
  - Playwright 浏览器内核不打包(体积过大)，首次运行自动下载
  - 建议在目标平台上分别执行本脚本(不能跨平台交叉编译)
"""
import os
import platform
import shutil
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEPS_DIR = os.path.join(SCRIPT_DIR, "deps")
VENV_DIR = os.path.join(DEPS_DIR, "venv")

if platform.system() == "Windows":
    VENV_PYTHON = os.path.join(VENV_DIR, "Scripts", "python.exe")
    PYWIN = True
else:
    VENV_PYTHON = os.path.join(VENV_DIR, "bin", "python")
    PYWIN = False


def ensure_pyinstaller():
    """确保 pyinstaller 已安装"""
    if not os.path.exists(VENV_PYTHON):
        print("[!] 请先运行一次 bili_login.py 初始化 deps/venv")
        sys.exit(1)
    subprocess.run([VENV_PYTHON, "-m", "pip", "install", "-q", "pyinstaller"],
                   check=True)


def find_playwright_driver():
    """定位 playwright driver 目录 (PyInstaller 需要打包)"""
    import playwright
    pkg_dir = os.path.dirname(playwright.__file__)
    driver = os.path.join(pkg_dir, "driver")
    if not os.path.isdir(driver):
        print("[!] 未找到 playwright driver: " + driver)
        sys.exit(1)
    return pkg_dir, driver


def main():
    clean = "--clean" in sys.argv

    print("=" * 50)
    print(f"平台: {platform.system()} {platform.machine()}")
    print("=" * 50)

    if clean and os.path.isdir(os.path.join(SCRIPT_DIR, "build")):
        shutil.rmtree(os.path.join(SCRIPT_DIR, "build"))
    if clean and os.path.isdir(os.path.join(SCRIPT_DIR, "dist")):
        shutil.rmtree(os.path.join(SCRIPT_DIR, "dist"))

    ensure_pyinstaller()
    pkg_dir, driver = find_playwright_driver()

    # 依赖 playwright 的 pyinstaller 打包 (官方推荐参数)
    sep = ";" if PYWIN else ":"
    cmd = [
        VENV_PYTHON, "-m", "PyInstaller",
        "--onefile",
        "--name", "bilibili-login",
        "--add-data", f"{driver}{sep}playwright/driver",
        "--hidden-import", "playwright._impl._driver",
        "--distpath", os.path.join(SCRIPT_DIR, "dist"),
        "--workpath", os.path.join(SCRIPT_DIR, "build"),
        "--specpath", os.path.join(SCRIPT_DIR, "build"),
        os.path.join(SCRIPT_DIR, "bili_login.py"),
    ]
    print("开始打包...")
    result = subprocess.run(cmd)
    if result.returncode != 0:
        print("[!] 打包失败")
        sys.exit(1)

    ext = ".exe" if PYWIN else ""
    out = os.path.join(SCRIPT_DIR, "dist", "bilibili-login" + ext)
    print(f"\n[OK] 打包完成: {out}")
    print("提示: 首次运行会提示安装 Chromium 内核 (约 180MB)")
    print("      Linux 无图形环境需先装: sudo apt-get install libnss3 libatk-bridge2.0-0 libxcomposite1")


if __name__ == "__main__":
    main()
