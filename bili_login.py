"""
B站扫码登录 - 自包含版
自动检测并安装依赖到 ./deps 目录，无需用户手动配置环境
"""
import sys
import os
import subprocess
import platform

# ============ 自举：确保依赖安装到本地 deps 目录 ============
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEPS_DIR = os.path.join(SCRIPT_DIR, "deps")
SITE_PACKAGES = None  # 将在下面设置

def ensure_deps():
    """确保 deps 目录存在并创建 .pth 文件"""
    global SITE_PACKAGES
    os.makedirs(DEPS_DIR, exist_ok=True)
    
    # 创建虚拟环境结构（如果不存在）
    venv_dir = os.path.join(DEPS_DIR, "venv")
    if not os.path.exists(venv_dir):
        # 创建最小化 venv
        subprocess.run([sys.executable, "-m", "venv", venv_dir], check=False)
    
    # 确定 site-packages 路径
    if platform.system() == "Windows":
        SITE_PACKAGES = os.path.join(venv_dir, "Lib", "site-packages")
    else:
        # Linux/macOS
        py_version = f"python{sys.version_info.major}.{sys.version_info.minor}"
        SITE_PACKAGES = os.path.join(venv_dir, "lib", py_version, "site-packages")
    
    # 添加到 Python 路径
    sp = SITE_PACKAGES
    if sp is not None and os.path.exists(sp):
        if sp not in sys.path:
            sys.path.insert(0, sp)
    
    return venv_dir

def check_module(module_name):
    """检查模块是否已安装"""
    try:
        __import__(module_name)
        return True
    except ImportError:
        return False

def install_package(package, venv_python):
    """安装单个包到本地 venv"""
    print(f"  正在安装 {package}...")
    try:
        subprocess.run(
            [venv_python, "-m", "pip", "install", "--upgrade", "pip"],
            capture_output=True, check=False
        )
        result = subprocess.run(
            [venv_python, "-m", "pip", "install", package],
            capture_output=True, text=True, timeout=300
        )
        if result.returncode != 0:
            print(f"  警告: {package} 安装可能有问题")
            print(f"  错误: {result.stderr[:200]}")
            return False
        return True
    except Exception as ex:
        print(f"  错误: {ex}")
        return False

def check_and_install_deps():
    """检查并安装所有依赖"""
    print("=" * 50)
    print("检查依赖环境...")
    
    venv_dir = ensure_deps()
    
    if platform.system() == "Windows":
        venv_python = os.path.join(venv_dir, "Scripts", "python.exe")
    else:
        venv_python = os.path.join(venv_dir, "bin", "python")
    
    # 需要安装的包
    required = {
        "requests": "requests",
        "qrcode": "qrcode[pil]",
        "PIL": "Pillow",
        "playwright": "playwright"
    }
    
    missing = []
    for mod, pkg in required.items():
        if not check_module(mod):
            missing.append((mod, pkg))
    
    if missing:
        print(f"发现 {len(missing)} 个缺失的依赖:")
        for mod, pkg in missing:
            print(f"  - {mod} ({pkg})")
        
        print(f"\n开始安装到: {DEPS_DIR}")
        for mod, pkg in missing:
            if not install_package(pkg, venv_python):
                print(f"\n错误: 无法安装 {pkg}")
                print("请检查网络连接或手动运行:")
                print(f"  {venv_python} -m pip install {pkg}")
                input("\n按回车键退出...")
                sys.exit(1)
        
        print("\n依赖安装完成！重新加载模块...")
        # 重新加载 sys.path
        sp = SITE_PACKAGES
        if sp is not None and os.path.exists(sp):
            import site
            site.addsitedir(sp)  # type: ignore[arg-type]
        
        # 验证安装
        failed = []
        for mod, pkg in required.items():
            if not check_module(mod):
                failed.append(mod)
        
        if failed:
            print(f"错误: 以下模块仍未安装成功: {', '.join(failed)}")
            input("按回车键退出...")
            sys.exit(1)
    else:
        print("所有依赖已就绪 ✓")
    
    print("=" * 50 + "\n")
    return venv_dir, venv_python

# ============ 主程序 ============
def main():
    # 第一步：确保依赖
    venv_dir, venv_python = check_and_install_deps()
    
    # 导入依赖（必须在 ensure_deps 之后）
    import asyncio
    import json
    import requests
    import qrcode
    from playwright.async_api import async_playwright
    
    output_dir = SCRIPT_DIR
    qr_path = os.path.join(output_dir, "bili_qrcode.png")
    bilibili_url = "https://www.bilibili.com"
    
    ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    
    def get_qrcode_key():
        """调用 B站 Web 端二维码生成 API"""
        url = "https://passport.bilibili.com/x/passport-login/web/qrcode/generate"
        r = requests.get(url, headers={"User-Agent": ua, "Referer": bilibili_url}, timeout=15)
        data = r.json()
        if data.get("code") != 0:
            raise RuntimeError(f"获取二维码失败: {data}")
        qrcode_key = data["data"]["qrcode_key"]
        scan_url = data["data"]["url"]
        return qrcode_key, scan_url
    
    def gen_qrcode_image(scan_url):
        """生成二维码图片并自动打开"""
        img = qrcode.make(scan_url)
        img.save(qr_path)
        # 自动用系统默认程序打开图片
        if platform.system() == "Windows":
            os.startfile(qr_path)
        elif platform.system() == "Darwin":  # macOS
            subprocess.run(["open", qr_path])
        else:  # Linux
            subprocess.run(["xdg-open", qr_path], capture_output=True)
    
    def save_results(cookies: list):
        import time as t_mod
        
        now = t_mod.time()
        
        # 构建基础 kv
        kv = {}
        # 构建含过期信息的完整记录
        full_info = {}
        for c in cookies:
            kv[c["name"]] = c["value"]
            exp = c.get("expires", -1)
            exp_str = "session"
            days_left = None
            if exp > 0:
                exp_str = t_mod.strftime("%Y-%m-%d %H:%M:%S", t_mod.localtime(exp))
                days_left = round((exp - now) / 86400, 1)
            full_info[c["name"]] = {
                "value": c["value"],
                "domain": c.get("domain", ""),
                "expires": exp,
                "expires_str": exp_str,
                "days_left": days_left,
            }
        
        kv_path = os.path.join(output_dir, "bili_cookies_latest.json")
        with open(kv_path, "w", encoding="utf-8") as f:
            json.dump(full_info, f, ensure_ascii=False, indent=2)
        
        # 保存一份纯 kv 给脚本使用
        kv_simple_path = os.path.join(output_dir, "bili_cookies_kv.json")
        with open(kv_simple_path, "w", encoding="utf-8") as f:
            json.dump(kv, f, ensure_ascii=False, indent=2)
        
        ns_path = os.path.join(output_dir, "bili_cookies_netscape.txt")
        with open(ns_path, "w", encoding="utf-8") as f:
            f.write("# Netscape HTTP Cookie File\n\n")
            for c in cookies:
                domain = c.get("domain", ".bilibili.com")
                flag = "TRUE" if domain.startswith(".") else "FALSE"
                path = c.get("path", "/")
                secure = "TRUE" if c.get("secure", False) else "FALSE"
                expires = str(int(c.get("expires", -1))) if c.get("expires", -1) != -1 else "0"
                f.write(f"{domain}\t{flag}\t{path}\t{secure}\t{expires}\t{c['name']}\t{c['value']}\n")
        return kv_path, ns_path, kv, full_info
    
    async def run_login():
        print("获取登录二维码...")
        qrcode_key, scan_url = get_qrcode_key()
        
        # 生成图片并自动打开
        gen_qrcode_image(scan_url)
        print(f"\n[QR] 二维码图片已打开: {qr_path}")
        print("      如未自动打开，请手动打开该文件")
        print(f"      请用 B站 App 扫描二维码\n")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={"width": 1280, "height": 800},  # pyright: ignore[reportArgumentType]
                user_agent=ua,
            )
            page = await context.new_page()
            await page.goto(bilibili_url, wait_until="domcontentloaded")
            
            # 轮询扫码状态
            logged_in = False
            redirect_url = None
            for i in range(360):
                poll_result = await page.evaluate("""
                    async (key) => {
                        const resp = await fetch(
                            "https://passport.bilibili.com/x/passport-login/web/qrcode/poll?qrcode_key=" + key + "&source=main-fe-header",
                            { credentials: "include" }
                        );
                        return await resp.json();
                    }
                """, qrcode_key)
                
                data = poll_result.get("data", {})
                code = data.get("code", -1)
                if code == 0:
                    logged_in = True
                    redirect_url = data.get("url", "")
                    break
                elif code == 86038:
                    print("\n[!] 二维码已失效，请重新运行")
                    await browser.close()
                    return
                elif code == 86090:
                    if i % 10 == 0:
                        print("  >> 已扫码，请在 App 上点击「确认登录」...")
                else:
                    if i % 30 == 0 and i > 0:
                        print(f"   .. 等待扫码... ({i}秒)")
                
                await asyncio.sleep(1)
            
            if not logged_in:
                print("超时")
                await browser.close()
                return
            
            print("\n[OK] 扫码确认成功！")
            
            if redirect_url and isinstance(redirect_url, str):
                await page.goto(redirect_url, wait_until="domcontentloaded")
                await asyncio.sleep(1)
            
            await page.goto(f"{bilibili_url}/", wait_until="networkidle")
            await asyncio.sleep(1.5)
            await page.goto(f"{bilibili_url}/video/BV1GJ411x7h7", wait_until="load")
            await asyncio.sleep(2)
            
            all_cookies = await context.cookies()
            kv_path, ns_path, kv, full_info = save_results(all_cookies)
            
            # 找出最早过期的认证 cookie
            auth_keys = ["SESSDATA", "bili_jct", "DedeUserID", "DedeUserID__ckMd5", "sid"]
            
            print(f"\n{'='*60}")
            print(f" {'='*10}  Cookie 详情 (共 {len(all_cookies)} 个) {'='*10}")
            print(f"{'='*60}")
            
            # 分组显示：认证 > 反爬/设备 > 偏好
            groups = {
                "认证凭证 (登录态核心)": auth_keys,
                "设备指纹 (浏览器 JS 生成)": ["buvid3", "buvid4", "buvid_fp", "_uuid", "rpdid", "buvid"],
                "反爬/风控": ["bili_ticket", "bili_ticket_expires", "b_nut", "b_lsid", "FEED_LIVE_VERSION"],
                "用户偏好": ["CURRENT_QUALITY", "CURRENT_FNVAL", "home_feed_column",
                            "theme-tip-show", "theme-avatar-tip-show", "browser_resolution"],
            }
            
            earliest = None
            earliest_name = ""
            
            for group_name, keys in groups.items():
                shown = False
                for k in keys:
                    if k not in full_info:
                        continue
                    info = full_info[k]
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
                        
                        # 跟踪最早过期
                        if earliest is None or days < earliest:
                            earliest = days
                            earliest_name = k
                    else:
                        deadline = "会话级(Session)"
                    
                    print(f"  {k}: {v[:40]}{'...' if len(v) > 40 else ''}")
                    expires_str = str(info.get("expires_str", ""))
                    print(f"        过期: {expires_str}  [{deadline}]")
            
            # 汇总
            print(f"\n{'='*60}")
            print(f" 文件输出:")
            print(f"   含过期信息: {kv_path}")
            print(f"   纯键值对:   {os.path.join(output_dir, 'bili_cookies_kv.json')}")
            print(f"   Netscape:   {ns_path}")
            
            if earliest is not None:
                days_early = earliest
                print(f"\n *** 最早过期: {earliest_name} ({days_early}天后)")
                if days_early < 7:
                    print(" *** 警告: 请尽快重新扫码登录！")
                elif days_early < 14:
                    print(f" *** 提示: 建议在 {earliest_name} 过期前重新扫码")
            print(f"{'='*60}")
            
            await browser.close()
    
    # 检查 Playwright 浏览器是否已安装
    def check_playwright_browsers():
        """检查 Chromium 是否已安装，如果没有提示安装"""
        if platform.system() == "Windows":
            browser_dir = os.path.expanduser("~/AppData/Local/ms-playwright")
        else:
            browser_dir = os.path.expanduser("~/.cache/ms-playwright")
        
        if os.path.exists(browser_dir):
            # 检查是否有 chromium 目录
            for item in os.listdir(browser_dir) if os.path.isdir(browser_dir) else []:
                if "chromium" in item.lower():
                    return True
        return False
    
    def install_playwright_browsers(python_exe):
        """安装 Playwright 浏览器"""
        print("\n" + "=" * 50)
        print("正在安装 Playwright Chromium 浏览器...")
        print("(这是首次运行，需要下载约 180MB)")
        print("=" * 50 + "\n")
        try:
            result = subprocess.run(
                [python_exe, "-m", "playwright", "install", "chromium"],
                capture_output=False, text=True, timeout=600
            )
            return result.returncode == 0
        except Exception as ex:
            print(f"安装失败: {ex}")
            return False
    
    # 检查浏览器
    if not check_playwright_browsers():
        if not install_playwright_browsers(venv_python):
            print("\n[!] 浏览器安装失败")
            print("请手动运行以下命令安装:")
            print(f"  {venv_python} -m playwright install chromium")
            print("\n或者如果你使用的是 Linux 服务器（无图形环境），")
            print("需要安装系统依赖:")
            print("  Ubuntu/Debian: sudo apt-get install libnss3 libatk-bridge2.0-0 libxcomposite1")
            input("\n按回车键退出...")
            return
    
    # 运行登录流程
    try:
        asyncio.run(run_login())
    except KeyboardInterrupt:
        print("\n\n用户中断")
    except Exception as e:
        print(f"\n[!] 错误: {e}")
        import traceback
        traceback.print_exc()
    
    input("\n按回车键退出...")

if __name__ == "__main__":
    main()
