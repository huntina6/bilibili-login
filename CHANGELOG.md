# Changelog

本项目所有重要变更均记录在此文件中。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [1.0.0] - 2026-08-04

### 新增
- 快速模式：已有有效 SESSDATA 时跳过扫码，载入浏览器刷新收集（顺带刷新 bili_ticket 反爬票据）
- 二维码失效自动重扫（最多 3 次）
- 网络请求自动重试（3 次退避），轮询异常自动恢复
- 登录成功后 nav 接口验证，显示账号昵称与 UID
- 终端二维码渲染（Unicode 半块字符），支持无桌面服务器
- CLI 参数：`--no-image` / `--force` / `--timeout` / `--quiet` / `--proxy` / `--no-update-check`
- GitHub 版本更新自检
- 代理支持（`--proxy`）
- 自动维护 `.gitignore`
- 依赖安装进度显示
- LICENSE (MIT)、requirements.txt、README（中/英）、CI 工作流、PyInstaller 打包脚本、定时刷新文档

### 变更
- 完整重写 bili_login.py（v2 架构）

## [0.1.0] - 2026-06-21

### 新增
- 初始版本：Playwright 无头浏览器实现 B站 Web 扫码登录
- 自动获取全套 Cookie（认证/设备指纹/反爬/偏好，20+ 个）
- 自包含依赖管理（deps/ 目录 venv）
- Cookie 过期时间追踪与分组展示
- 输出三种格式：完整 JSON / 纯 KV JSON / Netscape txt
- 跨平台：Windows / Linux / macOS
