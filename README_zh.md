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

ChapterPaste 可以载入章节文件夹，也可以按标题拆分 `.txt` 或 `.md` 整稿。程序会将章节号、标题、完整标题或正文复制到剪贴板，方便粘贴到发布页面。Windows 版支持 F7、F8 和 F9 全局热键，并可在松开 Ctrl+V 后自动切换队列。

程序只使用 Python 标准库和 tkinter，支持 Windows、macOS 与 Linux 上的 Python 3.8 及以上版本。Windows 剪贴板功能通过内置的 `ctypes` 调用系统接口。

## 工作流

![ChapterPaste 工作流](assets/workflow-sketch.jpg)

1. 载入分章文件夹或单个 `.txt` / `.md` 整稿，并设定需要发布的起止章节范围。
2. 选择队列模式（三步模式、标题+正文、或完整标题+正文），按顺序排入剪贴板队列。
3. 在发布后台直接按 `Ctrl+V` 粘贴——Windows 端松开按键后自动切入下一项，随时可用 `F7`、`F8`、`F9` 回退、前进或暂停。

## 功能

- 识别中英文标题、数字文件名、序章和整本稿件中的章节标题。
- 读取 UTF-8、带 BOM 的 UTF-8、带 BOM 的 UTF-16 和 GB18030 文件。
- 使用三步模式、标题加正文模式或完整标题加正文模式。
- 在本地保存进度、语言和主题偏好。
- 提供中英文界面以及浅色、深色主题。

## 运行

```console
python chapter_paste.py
python chapter_paste.py examples/sample_chapters --start 1 --end 3 --mode 3step
python -m chapter_paste --help
```

Windows 启动脚本支持传入可选来源路径。

```console
start_windows.bat examples/sample_chapters
```

使用 `python -B -m unittest discover -s tests -v` 运行标准库测试。

## 项目结构

```text
chapter-paste/
├── chapter_paste/
│   ├── app.py          Tkinter 界面与队列生命周期
│   ├── cli.py          命令行解析与延迟启动界面
│   ├── clipboard.py    剪贴板和按键状态访问
│   ├── constants.py    共享延迟、显示限制和虚拟键码
│   ├── hotkeys.py      自动切换状态机
│   ├── i18n.py         中英文文本和主题
│   ├── parser.py       章节解析与队列构建
│   └── state.py        本地进度原子保存
├── tests/              标准库单元测试
├── examples/           示例章节文件和整稿
├── assets/             项目图片和截图
├── .github/workflows/  CI 与 Windows 发布工作流
├── chapter_paste.py    兼容用脚本入口
├── start_windows.bat   Windows 启动脚本
├── pyproject.toml      包元数据和命令行入口
└── LICENSE             AGPL-3.0-only 源码许可
```

## 许可与商业授权

- **源码许可**：采用 [AGPL-3.0-only](LICENSE) 开源许可。
- **原创美术素材（`assets/`）**：保留所有权利（All Rights Reserved），详见 [ASSETS_LICENSE.md](ASSETS_LICENSE.md)。
- **商业授权**：作者 `teacherJ-1`。商业授权与合作事宜请联系 `cj698221@gmail.com`。
