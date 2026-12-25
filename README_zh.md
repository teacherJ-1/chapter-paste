<div align="center">

![ChapterPaste 手绘横幅](assets/banner-sketch.jpg)

# ChapterPaste

**零第三方运行时依赖的稿件分章剪贴板助手。**

[![CI](https://github.com/teacherJ-1/chapter-paste/actions/workflows/ci.yml/badge.svg)](https://github.com/teacherJ-1/chapter-paste/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/teacherJ-1/chapter-paste?color=2563eb)](https://github.com/teacherJ-1/chapter-paste/releases/latest)
[![Python](https://img.shields.io/badge/Python-3.8%2B-blue)]()
[![Dependencies](https://img.shields.io/badge/runtime%20dependencies-none-green)]()
[![AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-orange)](LICENSE)

[English](README.md) | **简体中文**

</div>

ChapterPaste 可以载入章节文件夹，也可以按标题拆分 `.txt` 或 `.md` 整稿。程序会将章节号、标题、完整标题或正文写入剪贴板，方便粘贴到发布后台。Windows 端支持 F7、F8、F9 全局热键以及松开 `Ctrl+V` 后自动切换队列（自动避开 `Ctrl+Shift+V`、外部剪贴板改动，并支持锁定目标窗口）。

程序仅使用 Python 标准库和 tkinter，支持 Windows、macOS 与 Linux 上的 Python 3.8 及以上版本。Windows 剪贴板与热键功能通过内置 `ctypes` 调用系统接口。

## 工作流

![ChapterPaste 工作流](assets/workflow-sketch.jpg)

1. 载入分章文件夹或单个 `.txt` / `.md` 整稿，可在界面中直接调整起止章节范围、切换延迟与重载稿件。
2. 选择队列模式（三步模式、标题+正文、或完整标题+正文），点击「复制」载入当前条目（启动自动恢复进度时不会静默覆盖系统剪贴板）。
3. 在发布后台按 `Ctrl+V`（macOS 为 `Cmd+V`）粘贴——Windows 端松开按键后自动切入下一项，不污染 `Win+V` 剪贴板历史与云剪贴板；若你在其他软件复制了别的内容，程序会自动暂停切换以免误覆盖。

## 功能

- 识别中英文章节名、中文数字（如 `第一百零三章`）、罗马数字（如 `Chapter IV`）、小数番外章节（如 `001.5_番外.txt`）、序章/楔子/尾声/终章/番外，以及含 YAML frontmatter 与代码块的 Markdown 整稿。
- 在完整标题中保留原始单位（`卷`、`回`、`Episode`、`Part`），并兼容文件名省略 `?` / `:` 等符号时的首行重复标题剥离。
- 自动识别 UTF-32 BOM、UTF-16 BOM、UTF-8 / UTF-8 BOM、Windows-1252 与 GB18030 编码。
- 写入剪贴板时自动排除 Windows 剪贴板历史与剪贴板监控；通过 `GetClipboardSequenceNumber` 校验所有权，并支持可选目标窗口锁定。
- 本地原子保存各稿件进度、完成状态、语言和主题偏好。
- 支持 `--list` / `--dry-run` 在终端直接检查解析出的章节，无需启动图形界面。

## 运行

```console
python chapter_paste.py
python chapter_paste.py examples/sample_chapters --start 1 --end 3 --mode 3step
python -m chapter_paste --list examples/sample_book.txt
python -m chapter_paste --help
```

以包形式安装后，`chapter-paste` 作为图形界面入口启动（Windows 下无黑框控制台），`chapter-paste-cli` 提供 `--list` / `--version` 等终端输出。

Windows 启动脚本支持传入可选来源路径：

```console
start_windows.bat examples/sample_chapters
```

使用 `python -B -m unittest discover -s tests -v` 运行标准库测试。

## 项目结构

```text
chapter-paste/
├── chapter_paste/
│   ├── app.py          Tkinter 界面与队列生命周期
│   ├── cli.py          命令行解析、--list 与延迟启动界面
│   ├── clipboard.py    剪贴板历史排除、序列号与 Win32 窗口查询
│   ├── constants.py    共享延迟、显示限制和虚拟键码
│   ├── guards.py       剪贴板所有权校验、窗口锁定与跳转解析
│   ├── headings.py     文件名/标题识别、frontmatter 与代码块过滤
│   ├── hotkeys.py      自动切换状态机
│   ├── i18n.py         中英文文本和主题
│   ├── numerals.py     中文/罗马数字解析与编码检测
│   ├── parser.py       章节模型、目录/整稿加载与队列构建
│   ├── state.py        本地进度原子保存
│   └── ui.py           Tkinter 布局与界面渲染
├── tests/              标准库单元测试
├── examples/           示例章节文件和整稿
├── assets/             项目图片和截图
├── .github/workflows/  CI 与 Windows 发布工作流
├── chapter_paste.py    兼容用脚本入口
├── start_windows.bat   Windows 启动脚本
├── pyproject.toml      包元数据与 GUI/CLI 入口
└── LICENSE             AGPL-3.0-only 源码许可
```

## 许可与商业授权

- **源码许可**：采用 [AGPL-3.0-only](LICENSE) 开源许可。
- **原创美术素材（`assets/`）**：保留所有权利（All Rights Reserved），详见 [ASSETS_LICENSE.md](ASSETS_LICENSE.md)。
- **商业授权**：作者 `teacherJ-1`。商业授权与合作事宜请联系 `cj698221@gmail.com`。
