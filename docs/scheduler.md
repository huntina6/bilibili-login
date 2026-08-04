# 定时刷新 Cookie 指南 (跨平台)

快速模式 (SESSDATA 有效时) 会自动刷新 `bili_ticket` 等反爬票据。
建议每 **25 天** 运行一次快速模式，保持所有 Cookie 新鲜。

> 注意：快速模式无需扫码；只有 SESSDATA 过期（约 180 天）时才需要手动扫码一次。

---

## Windows — 任务计划程序

```bat
schtasks /Create /SC DAILY /TN "BiliLoginRefresh" /ST 03:00 ^
  /TR "python C:\py\b\bili_login.py --quiet" /F
```

- `/SC DAILY` 每天执行，`/ST 03:00` 凌晨 3 点
- 查看: `schtasks /Query /TN "BiliLoginRefresh"`
- 删除: `schtasks /Delete /TN "BiliLoginRefresh" /F`

---

## Linux — crontab

```bash
crontab -e
# 每天凌晨 3 点执行 (注意写绝对路径)
0 3 * * * cd /path/to/bili-login && /usr/bin/python3 bili_login.py --quiet >> refresh.log 2>&1
```

查看: `crontab -l`

---

## macOS — launchd (推荐)

创建 `~/Library/LaunchAgents/com.bililogin.refresh.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.bililogin.refresh</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>/path/to/bili-login/bili_login.py</string>
        <string>--quiet</string>
    </array>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key><integer>3</integer>
        <key>Minute</key><integer>0</integer>
    </dict>
    <key>StandardOutPath</key>
    <string>/tmp/bililogin_refresh.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/bililogin_refresh.log</string>
</dict>
</plist>
```

加载:

```bash
launchctl load ~/Library/LaunchAgents/com.bililogin.refresh.plist
launchctl list | grep bililogin   # 查看是否运行
```

---

## SESSDATA 过期后怎么办

定时任务运行时会检测 SESSDATA 有效性：

- **有效** → 快速模式，自动刷新票据，无人值守 ✓
- **无效**（每 ~180 天一次）→ 脚本会进入扫码模式并等待 360 秒
  - 建议收到"等待扫码"提示时，手动运行一次并扫码
  - 或设置每天 03:00 提醒自己偶尔瞄一眼

## 小贴士

- 快速模式运行约 15~30 秒，占系统资源极少
- `--quiet` 模式下无二维码输出，只有登录失效时才打印提示
- 多账号可复制脚本目录分别配置
