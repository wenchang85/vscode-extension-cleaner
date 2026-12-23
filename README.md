# vscode-extension-cleaner

清理 VS Code 扩展目录中的历史版本，每个扩展只保留最新版本。

## 功能

- 按扩展标识 `publisher.name` 分组。
- 读取每个扩展目录中的 `package.json`。
- 使用 SemVer 规则比较版本号，保留最高版本。
- 同一最新版本存在多个平台目录时全部保留。
- 默认仅预览，确认后再执行删除。
- 跳过隐藏临时目录、符号链接和 junction。

## 环境要求

- Python 3.10 或更高版本。
- Windows、macOS 或 Linux。

## 使用方法

### 1. 预览清理结果

```bash
python clean_vscode_extensions.py
```

默认读取：

```text
~/.vscode/extensions
```

该命令只会打印将删除的目录，不会实际删除。

### 2. 执行清理

先完全退出 VS Code，然后运行：

```bash
python clean_vscode_extensions.py --apply
```

### 3. 指定扩展目录

```bash
python clean_vscode_extensions.py --extensions-dir /path/to/.vscode/extensions
```

如果确认要删除指定目录中的历史版本，可以追加 `--apply`：

```bash
python clean_vscode_extensions.py --extensions-dir /path/to/.vscode/extensions --apply
```

### 4. Windows 示例

```powershell
C:\Python314\python.exe .\clean_vscode_extensions.py
C:\Python314\python.exe .\clean_vscode_extensions.py --apply
```

## 参数

| 参数 | 说明 |
| --- | --- |
| `--extensions-dir` | 指定 VS Code 扩展目录，默认为 `~/.vscode/extensions` |
| `--apply` | 真正执行删除，不添加该参数时仅预览 |
| `-h`, `--help` | 显示帮助信息 |

## 清理规则

1. 只处理直接子目录中存在有效 `package.json` 的扩展目录。
2. 按 `publisher.name` 分组，版本号较大者保留。
3. 相同最新版本的不同平台目录会同时保留。
4. 无效清单、隐藏目录、符号链接和 junction 会被跳过。
5. 不修改 VS Code 的 `.obsolete` 和 `extensions.json` 文件。

## 注意事项

- 执行 `--apply` 前请退出 VS Code，避免文件被占用。
- 如果曾有意回滚到较旧版本，请先查看预览结果再决定是否删除。
- 建议首次运行时先使用默认预览模式。