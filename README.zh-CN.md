<img src="workflow/icon.png" width="80" height="80" alt="">

# 用 Alfred 打开 Cursor 和 Grok Build

[English](README.md) · [下载安装包](https://github.com/mfcguin/alfred-cursor-grok-build/releases/latest/download/Cursor-Grok-Build.alfredworkflow) · [版本记录](https://github.com/mfcguin/alfred-cursor-grok-build/releases)

在 Alfred 中选中项目后，按 **回车** 进入经典 IDE，按 **⌥ + 回车** 打开 Agent 窗口。也可以直接打开 Finder 当前目录，或搜索本地文件和文件夹。

## 安装

1. 在 macOS 上准备好已激活 Powerpack 的 Alfred，以及 Grok Build 或 Cursor。确认 `/usr/bin/python3` 的版本为 3.9 或更高。
2. 下载 [Cursor-Grok-Build.alfredworkflow](https://github.com/mfcguin/alfred-cursor-grok-build/releases/latest/download/Cursor-Grok-Build.alfredworkflow)，双击导入 Alfred。
3. 在 Alfred 中输入 `curr`，选一个最近打开的项目，按回车。

工作流直接调用编辑器自带的命令行工具，在 `/Applications` 和 `~/Applications` 中查找应用。默认优先使用 Grok Build，找不到时尝试 Cursor。切换窗口模式需要编辑器支持 `--classic` 和 `--glass`。

## 关键词

| 在 Alfred 中输入 | 用途 |
| --- | --- |
| `cur` | 新建窗口 |
| `curr` 或 `curr api` | 查看最近打开的本地文件夹、工作区和文件，支持按名称或路径筛选 |
| `curf README` | 使用 Alfred 搜索文件和文件夹 |
| `curp` | 打开最前面的 Finder 窗口所显示的目录 |
| `curp ~/Projects/My App` | 打开指定路径，支持空格，相对路径从用户主目录算起 |

**筛选最近项目**时，输入 `curr api client` 可以查找显示路径中同时含有这两个词的项目。搜索忽略大小写、词序和隐藏的主目录前缀。结果依次按名称完全匹配、名称前缀匹配、名称包含关键词和父目录匹配排列。清空关键词即可恢复最近打开的顺序。

| 快捷键 | 操作 |
| --- | --- |
| **↩ 回车** | 使用经典 IDE 打开 |
| **⌥ Option + ↩** | 使用 Agent 窗口打开 |
| **⌘ Command + ↩** | 在 Finder 中显示 |
| **⌃ Control + ↩** | 复制完整路径 |

后两项需要指定文件或目录。要调整首选编辑器或关键词，请进入 **Alfred Settings → Workflows → Cursor / Grok Build → Configure Workflow**。如果其他工作流已经使用 `cur`，可以把 **New window** 改为 `curi`。

## 本地数据和权限

- `curr` 以只读方式查询编辑器本地 SQLite 数据库中的最近记录，必要时尝试读取 JSON。部分 Grok Build 版本与 Cursor 共用存储目录。已失效的路径和远程工作区会被跳过。
- `curp` 不带参数时会向 Finder 查询当前目录。macOS 可能会询问是否允许自动化访问 Finder，也可以直接输入路径。
- 启动脚本本身不发起网络请求，不安装命令行工具，也不更改编辑器偏好设置。它根据你的选择把路径交给编辑器、Finder 或剪贴板。编辑器自身的联网和历史记录行为仍由编辑器控制。

## 构建和测试

在 macOS 上进入仓库根目录，用 Python 3.9 或更高版本执行以下命令。只依赖标准库。

```sh
python3 -B -m unittest discover -s tests -v
python3 -B build.py
```

测试使用临时文件并模拟外部命令。构建脚本生成 `dist/Cursor-Grok-Build.alfredworkflow` 并输出 SHA-256 校验值。安装包只包含 [info.plist](workflow/info.plist)、[launcher.py](workflow/launcher.py) 和 [icon.png](workflow/icon.png)。

本项目由社区独立维护，与 Alfred、Cursor 和 xAI 无隶属关系。
