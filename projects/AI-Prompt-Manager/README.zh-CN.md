# AI Prompt Manager · 0.1.0

[English](README.md)

使用本地 SQLite 管理提示词、模板和版本。界面为中文。

## Windows 快速启动
验证环境为 Node.js 26.13.1 和 npm。确保 3721 端口空闲，在 projects/AI-Prompt-Manager 子目录打开 PowerShell，依次运行

```powershell
npm.cmd ci --ignore-scripts --no-audit --no-fund
npm.cmd run build
$env:APM_NO_BROWSER='1'
npm.cmd start
```

手动打开 http://127.0.0.1:3721。在提示词编辑器填写标题和正文，点击保存，刷新后在提示词库查找标题。Ctrl+C 停止。数据库和备份请勿公开。浏览器测试采用临时端口，未验证桌面启动脚本。

## 许可

© 2026 许月绫 (xuyueling97-ctrl). 原创代码及随附文档采用 [MIT](LICENSE)。分发时请保留版权及许可声明。 第三方依赖、商标与引用内容适用各自条款。
