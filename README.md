# bilibili-login 🎫

B站扫码登录工具 — 基于 Playwright 无头浏览器，自动获取**全套 Cookie**（认证 / 设备指纹 / 反爬票据 / 用户偏好，20+ 个），并持续追踪每个 Cookie 的过期时间。

> 对比 TV 端 API 方案（只能拿到 SESSDATA 等 5 个认证 Cookie），本工具通过真实浏览器内核触发页面 JS，能拿到 `buvid3`、`bili_ticket`、`_uuid` 等浏览器端 Cookie，且无需弹出浏览器窗口。

---

## ✨ 功能特性

| 特性 | 说明 |
|------|------|
| 🖥️ 终端二维码 | Unicode 半块字符直接渲染，标准 80 列终端可显示，SSH 服务器也能扫码 |
| 🖼️ 图片双通道 | 同时生成二维码图片自动弹出，扫码不便时备用 |
| ⚡ 快速模式 | 已有有效 SESSDATA 时跳过扫码，自动载入刷新（顺带续期 bili_ticket 反爬票据） |
| 🔄 自动重扫 | 二维码失效自动重新获取（最多 3 次），无需手动重跑 |
| 🛡️ 网络重试 | 请求失败自动重试（3 次退避），轮询异常自动恢复 |
| ⏰ 过期追踪 | 分组展示每个 Cookie 的过期时间与剩余天数，临近过期自动预警 |
| 🔐 登录验证 | 扫码后用 nav 接口验证登录态，显示账号昵称与 UID |
| 📦 自包含依赖 | 自动检测并安装缺失的 Python 包到本地 `deps/` 目录，不污染系统环境 |
| 🌍 跨平台 | Windows / Linux / macOS，含无桌面服务器（`--no-image`） |

---

## 🚀 快速开始

```bash
# 只需要一个 Python 3.8+，其余全自动
python bili_login.py
```

首次运行会自动：
1. 创建 `deps/venv/` 并安装依赖（requests / qrcode / Pillow / playwright）
2. 下载 Playwright Chromium 内核（约 180MB，仅一次）
3. 生成二维码（终端显示 + 图片弹出）
4. 等待扫码 → 自动收集全部 Cookie 并展示过期时间

## 📖 命令行参数

```bash
python bili_login.py                  # 常规登录
python bili_login.py --no-image       # 纯终端模式（无桌面服务器）
python bili_login.py --force          # 强制重新扫码（忽略已有 Cookie）
python bili_login.py --timeout 600    # 扫码等待超时秒数（默认 360）
python bili_login.py --quiet          # 安静模式
```

## 📁 输出文件

| 文件 | 格式 | 用途 |
|------|------|------|
| `bili_cookies_latest.json` | 完整信息 | 每个 Cookie 含 value / domain / expires / days_left |
| `bili_cookies_kv.json` | 纯键值对 | `{"SESSDATA": "xxx", ...}` 脚本直接使用 |
| `bili_cookies_netscape.txt` | Netscape | curl / wget / yt-dlp 的 `--cookie` 参数直接使用 |
| `bili_qrcode.png` | 图片 | 登录二维码（扫码后自动清理或忽略） |

## ⏳ Cookie 有效期参考

| Cookie | 典型有效期 | 说明 |
|--------|:---:|------|
| SESSDATA / bili_jct / DedeUserID | ~180 天 | 主登录态，过期需重新扫码 |
| bili_ticket | 数小时~数天 | 反爬票据，访问页面自动刷新 |
| buvid3 / buvid4 / _uuid | 长期（~1 年） | 设备指纹，基本不失效 |

> 运行脚本即可查看精确的剩余天数；快速模式会顺带刷新 bili_ticket，保持票据新鲜。

## 🖥️ 终端二维码效果

```
==================================================
  请用 B站 App 扫描下方二维码
==================================================

  █▀▀▀▀▀█  ▄ ▄██▄ ▀ ▄▄██▄▄▄▄ ▀▄▄▄▄ ▀▄▄██▄▄ ▀▀▀▀▀▄▀▄▀▄█▀▀▄▄▀▀█▄█▄▄ ▀▄▄ ▄▀█▄███▄▀ █▀▀▀▀▀█
  █ ███ █ █▀█▄  ▀▄█▀▀▄▄▀▀▄▀ █ ▀▄▄ ▄▄█▀▄▄▀▀▄▄▄█▀▀ ▀▄▄▀▀▀ ▀▄▀▀▄▀ ▀ ▄▀▄ ▀ ▀▄▀▄ ▀▄  █ ███ █
  ...
```

## 🔧 环境要求

- Python 3.8+
- Windows / Linux / macOS
- Linux 无图形环境需安装系统库：
  ```bash
  sudo apt-get install libnss3 libatk-bridge2.0-0 libxcomposite1
  ```

## ⚖️ 免责声明

本项目仅供学习交流使用，请合理控制请求频率，勿对 B站 服务器造成压力，勿用于商业用途。
