# AI Prompt Manager · 0.1.0

[简体中文](README.zh-CN.md)

Manage prompts, templates and revisions in a local SQLite database. The interface is in Chinese.

## Windows quick start
Tested with Node.js 26.13.1 and npm. From the projects/AI-Prompt-Manager directory in PowerShell, with port 3721 free, run

```powershell
npm.cmd ci --ignore-scripts --no-audit --no-fund
npm.cmd run build
$env:APM_NO_BROWSER='1'
npm.cmd start
```

Open http://127.0.0.1:3721 manually. Choose 提示词编辑器, enter a title and body, click 保存, refresh and find the title in 提示词库. Stop with Ctrl+C. Keep data and backups private. Browser automation used a temporary port. Desktop launch scripts were not tested.

## License

© 2026 许月绫 (xuyueling97-ctrl). Original code and documentation are licensed under [MIT](LICENSE). Retain the copyright and license notices. Third-party dependencies, trademarks and quoted material retain their own terms.
