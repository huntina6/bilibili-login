# Contributing

感谢你考虑为 bilibili-login 贡献代码！

## 开发环境

```bash
# 克隆
git clone https://github.com/huntina6/bilibili-login.git
cd bilibili-login

# 安装依赖 (或直接运行 bili_login.py 让它自举)
python -m pip install -r requirements.txt
python -m playwright install chromium
```

## 提交规范

- 提交信息使用 Conventional Commits: `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `ci:`, `chore:`
- 中文或英文均可，但需能清楚描述变更
- 提交前运行 `python -m py_compile bili_login.py build.py` 确认无语法错误

## 跨平台注意

- 所有路径操作使用 `os.path.join`，禁止硬编码 `/` 或 `\`
- 终端输出避免使用 emoji（Windows GBK 终端兼容）
- 新增 CLI 参数需在 README.md 与 README_EN.md 同步更新
- 涉及 Playwright 的变更需在 Windows / Linux / macOS 三平台验证

## 测试

CI 会自动在 ubuntu / windows / macos × python 3.10-3.12 上运行语法检查与冒烟测试。

本地快速检查：

```bash
python -m py_compile bili_login.py build.py examples/use_cookies.py
python bili_login.py --help
```

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
