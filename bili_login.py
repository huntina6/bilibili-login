"""
B站扫码登录 - 自包含版 v2

功能:
- 自动检测并安装 Python 依赖到 ./deps 目录 (不污染系统环境)
- 自动检测并安装 Playwright Chromium 浏览器内核
- 终端直接渲染二维码 (Unicode 半块字符) + 生成图片双通道
- 已有有效 Cookie 自动跳过扫码 (快速模式)
- 二维码失效自动重扫 (最多 3 次)
- 网络请求自动重试 (3 次退避)
- 登录成功后调用 nav 接口验证并显示账号信息
- 二维码明文 URL 直接打印，方便手机浏览器打开
- 自动维护 .gitignore (忽略 cookie/二维码/deps)
- 启动时检查 GitHub 最新版本 (更新自检，失败静默)
- 代理支持 (--proxy)
- 跨平台: Windows / Linux / macOS (含无桌面服务器)

用法:
  python bili_login.py                  # 常规登录
  python bili_login.py --no-image       # 纯终端模式 (无桌面服务器)
  python bili_login.py --force          # 强制重新扫码 (忽略已有 Cookie)
  python bili_login.py --timeout 600    # 扫码等待超时 600 秒
  python bili_login.py --proxy http://127.0.0.1:7890  # 走代理
  python bili_login.py --quiet          # 安静模式 (精简输出)
"""
__version__ = "1.0.0"
import sys
import os
import subprocess
import platform
import argparse
import json
import time

# ============ 自举：确保依赖安装到本地 deps 目录 ============
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEPS_DIR = os.path.join(SCRIPT_DIR, "deps")
SITE_PACKAGES = None


def ensure_deps():
    """确保 deps 目录存在并创建 venv"""
    global SITE_PACKAGES
    os.makedirs(DEPS_DIR, exist_ok=True)

    venv_dir = os.path.join(DEPS_DIR, "venv")
    if not os.path.exists(venv_dir):
        subprocess.run([sys.executable, "-m", "venv", venv_dir], check=False)

    if platform.system() == "Windows":
        SITE_PACKAGES = os.path.join(venv_dir, "Lib", "site-packages")
    else:
        py_version = f"python{sys.version_info.major}.{sys.version_info.minor}"
        SITE_PACKAGES = os.path.join(venv_dir, "lib", py_version, "site-packages")

    sp = SITE_PACKAGES
    if sp is not None and os.path.exists(sp) and sp not in sys.path:
        sys.path.insert(0, sp)

    return venv_dir


def check_module(module_name):
    try:
        __import__(module_name)
        return True
    except ImportError:
        return False


def install_package(package, venv_python, quiet=False):
    """安装单个包到本地 venv，返回 (成功?, 错误信息)"""
    try:
        subprocess.run(
            [venv_python, "-m", "pip", "install", "--upgrade", "pip", "-q"],
            capture_output=True, check=False
        )
        cmd = [venv_python, "-m", "pip", "install", package, "-q"]
        if quiet:
            cmd.append("--quiet")
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=300
        )
        if result.returncode != 0:
            return False, result.stderr[:300]
        return True, ""
    except Exception as ex:
        return False, str(ex)


def check_and_install_deps(quiet=False):
    """检查并安装所有依赖，输出带进度"""
    print("=" * 50)
    print("检查依赖环境...")

    venv_dir = ensure_deps()

    if platform.system() == "Windows":
        venv_python = os.path.join(venv_dir, "Scripts", "python.exe")
    else:
        venv_python = os.path.join(venv_dir, "bin", "python")

    required = {
        "requests": "requests",
        "qrcode": "qrcode[pil]",
        "PIL": "Pillow",
        "playwright": "playwright",
    }

    missing = [(m, p) for m, p in required.items() if not check_module(m)]

    if missing:
        total = len(missing)
        print(f"发现 {total} 个缺失依赖，开始安装到: {DEPS_DIR}")
        ok_count = 0
        for idx, (mod, pkg) in enumerate(missing, 1):
            print(f"  [{idx}/{total}] 安装 {mod} ...")
            ok, err = install_package(pkg, venv_python, quiet)
            if ok:
                ok_count += 1
                print(f"      -> 完成")
            else:
                print(f"      -> 失败: {err}")

        if ok_count < total:
            print("\n[!] 部分依赖安装失败，请检查网络后重试，或手动运行:")
            print(f"    {venv_python} -m pip install " +
                  " ".join(p for m, p in missing if not check_module(m)))
            input("\n按回车键退出...")
            sys.exit(1)

        # 重新加载路径
        sp = SITE_PACKAGES
        if sp is not None and os.path.exists(sp):
            import site
            site.addsitedir(sp)

        failed = [m for m, _ in required.items() if not check_module(m)]
        if failed:
            print(f"[!] 仍缺少模块: {', '.join(failed)}")
            input("按回车键退出...")
            sys.exit(1)

        print(f"依赖安装完成 ({ok_count}/{total})")
    else:
        print("所有依赖已就绪")

    print("=" * 50 + "\n")
    return venv_dir, venv_python


# ============ 工具函数 ============
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
      "AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/125.0.0.0 Safari/537.36")
BILIBILI_URL = "https://www.bilibili.com"
OUTPUT_DIR = SCRIPT_DIR
QR_PATH = os.path.join(OUTPUT_DIR, "bili_qrcode.png")
KV_PATH = os.path.join(OUTPUT_DIR, "bili_cookies_latest.json")
KV_SIMPLE_PATH = os.path.join(OUTPUT_DIR, "bili_cookies_kv.json")
NS_PATH = os.path.join(OUTPUT_DIR, "bili_cookies_netscape.txt")


def parse_args():
    p = argparse.ArgumentParser(description="B站扫码登录工具")
    p.add_argument("--no-image", action="store_true",
                   help="不自动打开二维码图片 (纯终端模式，适合无桌面服务器)")
    p.add_argument("--force", action="store_true",
                   help="忽略已有 Cookie，强制重新扫码")
    p.add_argument("--timeout", type=int, default=360,
                   help="单次扫码等待超时秒数 (默认 360)")
    p.add_argument("--proxy", type=str, default=None,
                   help="HTTP 代理地址，如 http://127.0.0.1:7890")
    p.add_argument("--no-update-check", action="store_true",
                   help="跳过 GitHub 版本更新检查")
    p.add_argument("--quiet", action="store_true", help="安静模式")
    return p.parse_args()


def check_update(args, quiet=False):
    """检查 GitHub 最新版本 (失败静默，不阻塞)"""
    if args.no_update_check or args.quiet or quiet:
        return
    try:
        import requests as _r
        r = _r.get(
            "https://api.github.com/repos/huntina6/bilibili-login/releases/latest",
            headers={"User-Agent": UA},
            timeout=5,
        )
        if r.status_code == 200:
            tag = r.json().get("tag_name", "")
            if tag and tag.lstrip("v") != __version__:
                print(f"[UP] 发现新版本 {tag} (当前 {__version__})，"
                      f"更新: https://github.com/huntina6/bilibili-login/releases")
    except Exception:
        pass  # 静默失败


def retry_request(fn, retries=3, base_delay=2, what="请求"):
    """带退避的网络请求重试"""
    last_err = None
    for i in range(retries):
        try:
            return fn()
        except Exception as e:
            last_err = e
            if i < retries - 1:
                wait = base_delay * (i + 1)
                print(f"  [!] {what}失败: {e}，{wait}秒后重试 ({i+1}/{retries-1})")
                time.sleep(wait)
    raise RuntimeError(f"{what}失败 (已重试 {retries} 次): {last_err}")


def load_saved_cookies():
    """读取已保存的 Cookie (full_info + kv)"""
    try:
        with open(KV_PATH, encoding="utf-8") as f:
            full_info = json.load(f)
    except Exception:
        return None, None
    try:
        with open(KV_SIMPLE_PATH, encoding="utf-8") as f:
            kv = json.load(f)
    except Exception:
        kv = {k: v.get("value", "") for k, v in full_info.items()}
    return full_info, kv


def kv_to_cookie_string(kv):
    """kv dict -> 'k1=v1; k2=v2'"""
    return "; ".join(f"{k}={v}" for k, v in kv.items() if v)


def verify_cookie_with_nav(cookie_str, proxy=None):
    """用 nav 接口验证 cookie，返回 (uname, mid) 或 None"""
    import requests
    kwargs = {"timeout": 15}
    if proxy:
        kwargs["proxies"] = {"http": proxy, "https": proxy}
    r = requests.get(
        "https://api.bilibili.com/x/web-interface/nav",
        headers={"User-Agent": UA, "Cookie": cookie_str,
                 "Referer": "https://www.bilibili.com/"},
        **kwargs,
    )
    data = r.json()
    if data.get("code") == 0 and data.get("data", {}).get("isLogin"):
        d = data["data"]
        return d.get("uname", ""), d.get("mid", "")
    return None


def ensure_gitignore():
    """自动维护 .gitignore，忽略敏感/本地文件"""
    if not os.path.isdir(os.path.join(SCRIPT_DIR, ".git")):
        return
    gi_path = os.path.join(SCRIPT_DIR, ".gitignore")
    need = ["bili_cookies*.json", "bili_cookies*.txt", "bili_qrcode.png",
            "deps/", "debug.log"]
    try:
        content = ""
        if os.path.exists(gi_path):
            with open(gi_path, encoding="utf-8") as f:
                content = f.read()
        added = [ln for ln in need if ln not in content]
        if added:
            if content and not content.endswith("\n"):
                content += "\n"
            content += "\n".join(added) + "\n"
            with open(gi_path, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"[Git] 已自动更新 .gitignore: {', '.join(added)}")
    except Exception:
        pass


def check_playwright_browsers():
    """检查 Playwright Chromium 是否已安装"""
    if platform.system() == "Windows":
        browser_dir = os.path.expanduser("~/AppData/Local/ms-playwright")
    else:
        browser_dir = os.path.expanduser("~/.cache/ms-playwright")
    if os.path.isdir(browser_dir):
        return any("chromium" in item.lower()
                   for item in os.listdir(browser_dir))
    return False


def install_playwright_browsers(python_exe):
    """安装 Playwright Chromium 浏览器"""
    print("\n" + "=" * 50)
    print("正在安装 Playwright Chromium 浏览器...")
    print("(首次运行需下载约 180MB，请耐心等待)")
    print("=" * 50 + "\n")
    try:
        result = subprocess.run(
            [python_exe, "-m", "playwright", "install", "chromium"],
            timeout=600,
        )
        return result.returncode == 0
    except Exception as ex:
        print(f"安装失败: {ex}")
        return False


# ============ 主程序 ============
def main():
    # 终端 UTF-8 输出（支持 \u2588\u2580\u2584 块字符二维码）
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    args = parse_args()
    quiet = args.quiet

    # 第一步：确保依赖
    venv_dir, venv_python = check_and_install_deps(quiet)

    # 导入依赖（必须在 ensure_deps 之后）
    import asyncio
    import requests
    import qrcode
    from playwright.async_api import async_playwright

    # 维护 .gitignore
    ensure_gitignore()

    # 更新自检
    check_update(args)

    def get_qrcode_key():
        """调用 B站 Web 端二维码生成 API (带重试 + 代理)"""
        def _do():
            kwargs = {"timeout": 15}
            if args.proxy:
                kwargs["proxies"] = {"http": args.proxy, "https": args.proxy}
            r = requests.get(
                "https://passport.bilibili.com/x/passport-login/web/qrcode/generate",
                headers={"User-Agent": UA, "Referer": BILIBILI_URL}, **kwargs)
            data = r.json()
            if data.get("code") != 0:
                raise RuntimeError(f"API 返回错误: {data}")
            return data["data"]["qrcode_key"], data["data"]["url"]
        return retry_request(_do, what="获取二维码")

    def gen_qrcode_image(scan_url):
        """生成二维码图片并自动打开 (--no-image 时只生成不打开)"""
        img = qrcode.make(scan_url)
        img.save(QR_PATH)
        if args.no_image:
            print(f"[QR] 图片已生成(未打开): {QR_PATH}")
            return
        try:
            if platform.system() == "Windows":
                os.startfile(QR_PATH)
            elif platform.system() == "Darwin":
                subprocess.run(["open", QR_PATH], capture_output=True)
            else:
                subprocess.run(["xdg-open", QR_PATH], capture_output=True)
        except Exception:
            pass
        print(f"[QR] 二维码图片已生成: {QR_PATH}")

    def print_qrcode_terminal(scan_url):
        """终端直接渲染二维码 (Unicode 半块字符)"""
        try:
            qr = qrcode.QRCode(border=2,
                               error_correction=qrcode.constants.ERROR_CORRECT_M)
            qr.add_data(scan_url)
            qr.make(fit=True)
            matrix = qr.get_matrix()
            n = len(matrix)

            try:
                cols = os.get_terminal_size().columns
            except Exception:
                cols = 80
            if n > cols - 2:
                print(f"[!] 二维码宽 {n} 列，超出终端 {cols} 列，请使用图片")
                return False

            for i in range(0, n, 2):
                line = ""
                row1 = matrix[i]
                row2 = matrix[i + 1] if i + 1 < n else [False] * n
                for c1, c2 in zip(row1, row2):
                    if c1 and c2:
                        line += "\u2588"
                    elif c1:
                        line += "\u2580"
                    elif c2:
                        line += "\u2584"
                    else:
                        line += " "
                print(line)
            return True
        except Exception:
            # 回退：ASCII 版本
            try:
                qr = qrcode.QRCode(border=2,
                                   error_correction=qrcode.constants.ERROR_CORRECT_M)
                qr.add_data(scan_url)
                qr.make(fit=True)
                for row in qr.get_matrix():
                    print("".join("##" if c else "  " for c in row))
                return True
            except Exception:
                return False

    def show_qrcode(scan_url):
        """终端 + 图片 + 明文 URL 三通道展示"""
        print(f"\n{'='*50}")
        print("  请用 B站 App 扫描下方二维码")
        print(f"{'='*50}\n")
        shown = print_qrcode_terminal(scan_url)
        print()
        if shown:
            print("[QR] 同时生成了图片: " + QR_PATH +
                  " (终端扫码不便时可打开)")
        else:
            print("[QR] 二维码图片: " + QR_PATH)
        print("[URL] " + scan_url)
        print()

    def save_results(cookies):
        now = time.time()
        kv = {}
        full_info = {}
        for c in cookies:
            kv[c["name"]] = c["value"]
            exp = c.get("expires", -1)
            exp_str = "session"
            days_left = None
            if exp > 0:
                exp_str = time.strftime("%Y-%m-%d %H:%M:%S",
                                        time.localtime(exp))
                days_left = round((exp - now) / 86400, 1)
            full_info[c["name"]] = {
                "value": c["value"],
                "domain": c.get("domain", ""),
                "expires": exp,
                "expires_str": exp_str,
                "days_left": days_left,
            }

        with open(KV_PATH, "w", encoding="utf-8") as f:
            json.dump(full_info, f, ensure_ascii=False, indent=2)
        with open(KV_SIMPLE_PATH, "w", encoding="utf-8") as f:
            json.dump(kv, f, ensure_ascii=False, indent=2)
        with open(NS_PATH, "w", encoding="utf-8") as f:
            f.write("# Netscape HTTP Cookie File\n\n")
            for c in cookies:
                domain = c.get("domain", ".bilibili.com")
                flag = "TRUE" if domain.startswith(".") else "FALSE"
                path = c.get("path", "/")
                secure = "TRUE" if c.get("secure", False) else "FALSE"
                exp = c.get("expires", -1)
                expires = str(int(exp)) if exp != -1 else "0"
                f.write(f"{domain}\t{flag}\t{path}\t{secure}\t{expires}"
                        f"\t{c['name']}\t{c['value']}\n")
        return kv, full_info

    def print_summary(kv, full_info):
        """分组展示 Cookie 及过期时间"""
        auth_keys = ["SESSDATA", "bili_jct", "DedeUserID",
                     "DedeUserID__ckMd5", "sid"]
        groups = {
            "认证凭证 (登录态核心)": auth_keys,
            "设备指纹 (浏览器 JS 生成)": ["buvid3", "buvid4", "buvid_fp",
                                        "_uuid", "rpdid", "buvid"],
            "反爬/风控": ["bili_ticket", "bili_ticket_expires", "b_nut",
                        "b_lsid", "FEED_LIVE_VERSION"],
            "用户偏好": ["CURRENT_QUALITY", "CURRENT_FNVAL",
                       "home_feed_column", "theme-tip-show",
                       "theme-avatar-tip-show", "browser_resolution"],
        }
        print(f"\n{'='*60}")
        print(f"  Cookie 详情 (共 {len(kv)} 个)")
        print(f"{'='*60}")

        earliest = None
        earliest_name = ""
        for group_name, keys in groups.items():
            shown = False
            for k in keys:
                info = full_info.get(k)
                if not info:
                    continue
                if not shown:
                    print(f"\n-- {group_name} --")
                    shown = True
                v = str(info.get("value", ""))
                days = info.get("days_left")
                if days is not None:
                    deadline = f"{days}天"
                    if days < 7:
                        deadline += " !! 临近过期 !!"
                    elif days < 14:
                        deadline += " (建议重扫)"
                    if earliest is None or days < earliest:
                        earliest = days
                        earliest_name = k
                else:
                    deadline = "会话级(Session)"
                print(f"  {k}: {v[:40]}{'...' if len(v) > 40 else ''}")
                print(f"        过期: {info.get('expires_str','')}  [{deadline}]")

        print(f"\n{'='*60}")
        print(f" [JSON] 含过期信息: {KV_PATH}")
        print(f" [JSON] 纯键值对:   {KV_SIMPLE_PATH}")
        print(f" [TXT]  Netscape:   {NS_PATH}")
        if earliest is not None:
            print(f"\n *** 最早过期: {earliest_name} ({earliest}天后)")
            if earliest < 7:
                print(" *** 警告: 请尽快重新扫码登录！")
            elif earliest < 14:
                print(f" *** 提示: 建议在 {earliest_name} 过期前重新扫码")
        print(f"{'='*60}")

    async def quick_mode(context, browser):
        """快速模式：已有有效 Cookie，载入浏览器刷新收集"""
        print("[OK] 检测到有效 Cookie，进入快速模式 (跳过扫码)")
        page = await context.new_page()
        await page.goto(BILIBILI_URL, wait_until="domcontentloaded")
        await asyncio.sleep(1)
        await page.goto(f"{BILIBILI_URL}/video/BV1GJ411x7h7",
                        wait_until="load")
        await asyncio.sleep(2)
        all_cookies = await context.cookies()
        kv, full_info = save_results(all_cookies)
        print_summary(kv, full_info)
        await browser.close()

    async def full_login(browser):
        """完整扫码登录流程"""
        max_refresh = 3
        refresh_count = 0
        logged_in = False
        redirect_url = None

        while refresh_count <= max_refresh:
            # 获取新二维码
            print("获取登录二维码...")
            try:
                qrcode_key, scan_url = get_qrcode_key()
            except Exception as e:
                print(f"[!] {e}")
                await browser.close()
                return

            show_qrcode(scan_url)

            launch_kwargs = {"headless": True}
            if args.proxy:
                launch_kwargs["proxy"] = {"server": args.proxy}
            context = await browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent=UA,
            )
            page = await context.new_page()
            await page.goto(BILIBILI_URL, wait_until="domcontentloaded")

            # 轮询扫码状态
            expired = False
            for i in range(args.timeout):
                try:
                    poll_result = await page.evaluate("""
                        async (key) => {
                            const resp = await fetch(
                                "https://passport.bilibili.com/x/passport-login/web/qrcode/poll?qrcode_key=" + key + "&source=main-fe-header",
                                { credentials: "include" }
                            );
                            return await resp.json();
                        }
                    """, qrcode_key)
                except Exception as e:
                    if i % 10 == 0:
                        print(f"  [!] 轮询异常: {e} (自动重试)")
                    continue

                data = poll_result.get("data", {})
                code = data.get("code", -1)
                if code == 0:
                    logged_in = True
                    redirect_url = data.get("url", "")
                    break
                elif code == 86038:
                    print("\n[!] 二维码已失效")
                    expired = True
                    break
                elif code == 86090:
                    if i % 10 == 0:
                        print("  >> 已扫码，请在 App 上点击「确认登录」...")
                else:
                    if i % 30 == 0 and i > 0:
                        print(f"  .. 等待扫码... ({i}秒)")

                await asyncio.sleep(1)

            await context.close()

            if logged_in:
                break
            if expired:
                refresh_count += 1
                if refresh_count > max_refresh:
                    print(f"[!] 二维码连续失效 {max_refresh} 次，请稍后再试")
                    await browser.close()
                    return
                print(f"[*] 自动获取新二维码 ({refresh_count}/{max_refresh})...")
                continue
            # 超时
            print(f"[!] 等待扫码超时 ({args.timeout}秒)")
            await browser.close()
            return

        print("\n[OK] 扫码确认成功！")

        # 新 context 收集 cookie
        context = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent=UA,
        )
        page = await context.new_page()

        if redirect_url and isinstance(redirect_url, str):
            await page.goto(redirect_url, wait_until="domcontentloaded")
            await asyncio.sleep(1)

        await page.goto(f"{BILIBILI_URL}/", wait_until="networkidle")
        await asyncio.sleep(1.5)
        await page.goto(f"{BILIBILI_URL}/video/BV1GJ411x7h7",
                        wait_until="load")
        await asyncio.sleep(2)

        all_cookies = await context.cookies()
        kv, full_info = save_results(all_cookies)
        await browser.close()

        # 登录态验证 (nav)
        cookie_str = kv_to_cookie_string(kv)
        if cookie_str:
            try:
                result = verify_cookie_with_nav(cookie_str, args.proxy)
                if result:
                    uname, mid = result
                    print(f"\n[OK] 登录态验证通过: {uname} (UID: {mid})")
                else:
                    print("\n[!] 警告: nav 接口验证未通过，cookie 可能异常")
            except Exception as e:
                print(f"\n[!] 验证请求失败: {e}")

        print_summary(kv, full_info)

    # ============ 执行流程 ============
    # 检查浏览器内核
    if not check_playwright_browsers():
        if not install_playwright_browsers(venv_python):
            print("\n[!] 浏览器安装失败")
            print(f"    {venv_python} -m playwright install chromium")
            print("\n[Linux 无图形环境] 还需安装系统依赖:")
            print("    sudo apt-get install libnss3 libatk-bridge2.0-0 libxcomposite1")
            input("\n按回车键退出...")
            return

    # 快速模式判断：已有 Cookie 且 SESSDATA 剩余有效期 > 7 天
    use_quick = False
    if not args.force:
        full_info, kv = load_saved_cookies()
        if kv and full_info and kv.get("SESSDATA"):
            sess = full_info.get("SESSDATA", {})
            exp = sess.get("expires", 0)
            if exp > time.time() + 7 * 86400:
                # 用 nav 验证一次
                try:
                    cookie_str = kv_to_cookie_string(kv)
                    result = verify_cookie_with_nav(cookie_str, args.proxy)
                    if result:
                        use_quick = True
                        print(f"[OK] 已有有效登录态: {result[0]} (UID: {result[1]})")
                        print(f"     (剩余 {round((exp - time.time())/86400,1)} 天)")
                        if not args.force:
                            print(f"     如需强制重新扫码: python {os.path.basename(__file__)} --force")
                except Exception:
                    pass

    async def run_async():
        """异步入口：快速模式或完整扫码"""
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            launch_kwargs = {"headless": True}
            if args.proxy:
                launch_kwargs["proxy"] = {"server": args.proxy}
            browser = await p.chromium.launch(**launch_kwargs)
            if use_quick:
                # 载入已有 cookie 并刷新收集
                full_info_old, kv_old = load_saved_cookies()
                context = await browser.new_context(
                    viewport={"width": 1280, "height": 800},
                    user_agent=UA,
                )
                pw_cookies = []
                for name, info in full_info_old.items():
                    exp = info.get("expires", -1)
                    c = {
                        "name": name,
                        "value": info.get("value", ""),
                        "domain": info.get("domain", ".bilibili.com"),
                        "path": "/",
                    }
                    if exp > 0:
                        c["expires"] = exp
                    pw_cookies.append(c)
                await context.add_cookies(pw_cookies)
                page = await context.new_page()
                await page.goto(BILIBILI_URL, wait_until="domcontentloaded")
                await asyncio.sleep(1)
                await page.goto(f"{BILIBILI_URL}/video/BV1GJ411x7h7",
                                wait_until="load")
                await asyncio.sleep(2)
                all_cookies = await context.cookies()
                kv_out, full_info_out = save_results(all_cookies)
                await browser.close()
                print_summary(kv_out, full_info_out)
            else:
                await full_login(browser)

    try:
        asyncio.run(run_async())
    except KeyboardInterrupt:
        print("\n\n用户中断")
    except Exception as e:
        print(f"\n[!] 错误: {e}")
        import traceback
        traceback.print_exc()

    if not quiet:
        input("\n按回车键退出...")


if __name__ == "__main__":
    main()
