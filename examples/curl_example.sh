#!/usr/bin/env bash
# Cookie 使用示例 - curl 版
# 运行前先执行 bili_login.py 获取 Cookie（生成 bili_cookies_netscape.txt）

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COOKIE_FILE="$SCRIPT_DIR/../bili_cookies_netscape.txt"

if [ ! -f "$COOKIE_FILE" ]; then
    echo "错误: 未找到 $COOKIE_FILE"
    echo "请先运行: python bili_login.py"
    exit 1
fi

# 示例 1: 验证登录态
echo "== [1] 验证登录态 =="
curl -s -b "$COOKIE_FILE" \
    -H "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36" \
    -H "Referer: https://www.bilibili.com/" \
    "https://api.bilibili.com/x/web-interface/nav" | python -m json.tool | head -20

# 示例 2: 查直播间状态
echo ""
echo "== [2] 查直播间状态 =="
curl -s -b "$COOKIE_FILE" \
    -H "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36" \
    "https://api.live.bilibili.com/room/v1/Room/get_info?room_id=22389206" | python -m json.tool | head -15

# 示例 3: yt-dlp 下载 B站视频 (Netscape 格式直接可用)
# echo ""
# echo "== [3] yt-dlp 示例 (取消注释启用) =="
# yt-dlp --cookies "$COOKIE_FILE" "https://www.bilibili.com/video/BV1GJ411x7h7"
