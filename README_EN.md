# bilibili-login 🎫

Bilibili QR-code login tool built on Playwright headless browser. Automatically captures the **full cookie set** (auth / device fingerprint / anti-bot tickets / user preferences, 20+ cookies) and tracks every cookie's expiration.

> Unlike the TV-end API approach (which only returns ~5 auth cookies), this tool drives a real browser engine to trigger page JS, so it also captures browser-side cookies like `buvid3`, `bili_ticket`, `_uuid` — without ever showing a browser window.

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🖥️ Terminal QR code | Rendered with Unicode half-block chars, fits a standard 80-col terminal, works over SSH |
| 🖼️ Image fallback | QR code image is also generated and auto-opened |
| ⚡ Quick mode | Skips scanning when a valid SESSDATA exists; reloads and refreshes cookies (also renews `bili_ticket`) |
| 🔄 Auto re-scan | Automatically fetches a new QR code when one expires (up to 3 times) |
| 🛡️ Retry logic | Auto-retries failed requests (3 attempts with backoff) |
| ⏰ Expiry tracking | Groups cookies and shows expiry dates / days left, warns before expiry |
| 🔐 Login verification | Verifies the session via the `nav` API, shows username & UID |
| 📦 Self-contained deps | Auto-installs missing packages into a local `deps/` venv — no system pollution |
| 🌍 Cross-platform | Windows / Linux / macOS, including headless servers (`--no-image`) |
| 🌐 Proxy support | `--proxy` for restricted networks |
| 🔔 Update check | Checks GitHub for new releases on startup (silent on failure) |

---

## 🚀 Quick Start

```bash
# Only needs Python 3.8+; everything else is automatic
python bili_login.py
```

First run will:
1. Create `deps/venv/` and install dependencies (requests / qrcode / Pillow / playwright)
2. Download the Playwright Chromium engine (~180 MB, one-time)
3. Show the QR code (terminal + image)
4. Wait for the scan → collect all cookies and print their expiry info

## 📖 CLI Options

```bash
python bili_login.py                      # normal login
python bili_login.py --no-image           # terminal-only (headless server)
python bili_login.py --force              # force re-scan (ignore existing cookies)
python bili_login.py --timeout 600        # scan wait timeout in seconds (default 360)
python bili_login.py --proxy http://127.0.0.1:7890   # use an HTTP proxy
python bili_login.py --no-update-check    # skip the GitHub update check
python bili_login.py --quiet              # quiet mode
```

## 📁 Output Files

| File | Format | Purpose |
|------|--------|---------|
| `bili_cookies_latest.json` | Full info | value / domain / expires / days_left per cookie |
| `bili_cookies_kv.json` | Key-value | `{"SESSDATA": "xxx", ...}` for scripts |
| `bili_cookies_netscape.txt` | Netscape | ready for curl / wget / yt-dlp `--cookie` |
| `bili_qrcode.png` | Image | Login QR code |

## ⏳ Cookie Lifetime Reference

| Cookie | Typical lifetime | Notes |
|--------|:---:|-------|
| SESSDATA / bili_jct / DedeUserID | ~180 days | Main session; re-scan when expired |
| bili_ticket | hours~days | Anti-bot ticket, auto-refreshed on page visits |
| buvid3 / buvid4 / _uuid | ~1 year | Device fingerprints, effectively permanent |

> Run the script to see exact days left; quick mode also refreshes `bili_ticket`.

## 📦 Packaging & Scheduling

- **Build standalone executables**: `python build.py` (uses PyInstaller; Windows `.exe` / Linux / macOS binaries)
- **Scheduled refresh**: see [docs/scheduler.md](docs/scheduler.md) for Windows Task Scheduler, Linux cron, and macOS launchd setups

## 🔧 Requirements

- Python 3.8+
- Windows / Linux / macOS
- Linux headless servers need system libs:
  ```bash
  sudo apt-get install libnss3 libatk-bridge2.0-0 libxcomposite1
  ```

## 🤝 Contributing

See [CONTRIBUTING](CONTRIBUTING.md) — keep it simple, PRs welcome.

## ⚖️ Disclaimer

For learning purposes only. Use reasonable polling intervals, do not stress Bilibili's servers, and do not use commercially.
