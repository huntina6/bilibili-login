#!/usr/bin/env python3
"""
Cookie 使用示例 - Python requests 版

运行前先执行 bili_login.py 获取 Cookie，然后:
    python examples/use_cookies.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests  # noqa: E402

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
      "AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/125.0.0.0 Safari/537.36")


def load_cookie_string():
    """从 bili_cookies_kv.json 读取并拼接 Cookie 字符串"""
    kv_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "bili_cookies_kv.json")
    with open(kv_path, encoding="utf-8") as f:
        kv = json.load(f)
    return "; ".join(f"{k}={v}" for k, v in kv.items() if v)


def main():
    cookie = load_cookie_string()
    session = requests.Session()
    session.headers.update({
        "User-Agent": UA,
        "Referer": "https://www.bilibili.com/",
        "Cookie": cookie,
    })

    # 示例 1: 验证登录态 (nav)
    r = session.get("https://api.bilibili.com/x/web-interface/nav", timeout=15)
    data = r.json()
    if data.get("code") == 0 and data.get("data", {}).get("isLogin"):
        d = data["data"]
        print(f"[1] 登录态有效: {d['uname']} (UID: {d['mid']})")
    else:
        print("[1] 登录态无效: Cookie 已过期，请重新运行 bili_login.py")
        return

    # 示例 2: 查用户信息 (公开接口, 无需登录)
    r = session.get("https://api.bilibili.com/x/web-interface/card",
                    params={"mid": 371096105}, timeout=15)
    data = r.json()
    if data.get("code") == 0:
        card = data["data"]["card"]
        print(f"[2] 用户: {card['name']} | 粉丝: {card['fans']} | 关注: {card['attention']}")

    # 示例 3: 查直播间状态 (公开接口)
    r = session.get("https://api.live.bilibili.com/room/v1/Room/get_info",
                    params={"room_id": 22389206}, timeout=15)
    data = r.json()
    if data.get("code") == 0:
        room = data["data"]
        status = {0: "未开播", 1: "直播中", 2: "轮播"}.get(room["live_status"], "未知")
        print(f"[3] 直播间: {room['title']} | 状态: {status}")


if __name__ == "__main__":
    main()
