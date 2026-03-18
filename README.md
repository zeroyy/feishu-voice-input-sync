# Feishu Voice Input Sync

`Feishu Voice Input Sync` 是一个运行在 macOS 上的小工具：监听飞书机器人可接收到的文本消息，把内容逐条追加到本地 Markdown 文件，并把最新一条正文同步到系统剪贴板。

## Features

- 通过飞书长连接接收 `im.message.receive_v1` 消息事件
- 仅处理文本消息，忽略非文本内容
- 按日期分组追加到本地 Markdown 文件
- 将最新一条消息正文写入 macOS 剪贴板
- 支持按固定 `chat_id` 过滤单个会话

## Project Structure

- `feishu_voice_input/`：程序主代码
- `docs/brief-requirements.md`：需求简述
- `docs/implementation-plan.md`：实施思路
- `docs/design-overview.md`：设计文档
- `docs/github-publish-guide.md`：GitHub 开源发布指南

## Requirements

- macOS
- Python 3.10+
- 已创建并发布的飞书自建应用
- 飞书应用已开启机器人能力、消息权限和 `im.message.receive_v1` 事件订阅

## Quick Start

1. 创建虚拟环境并安装依赖：

```bash
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
```

2. 复制配置模板：

```bash
cp .env.example .env
```

3. 编辑 `.env`：

```env
FEISHU_APP_ID=你的AppID
FEISHU_APP_SECRET=你的AppSecret
OUTPUT_MD_PATH=./data/notes.md
TARGET_CHAT_ID=
LOG_LEVEL=INFO
```

4. 启动程序：

```bash
./.venv/bin/python -m feishu_voice_input
```

## Configuration

- `FEISHU_APP_ID`：飞书应用 App ID
- `FEISHU_APP_SECRET`：飞书应用 App Secret
- `OUTPUT_MD_PATH`：Markdown 输出文件路径
- `TARGET_CHAT_ID`：可选，仅处理指定会话
- `LOG_LEVEL`：日志级别，默认 `INFO`

## Output Example

```md
## 2026-03-18

- 23:18:10 | ou_xxx | p2p | oc_xxx
  今天下午三点提醒我整理需求。
```

## Notes

- Markdown 落盘优先于剪贴板写入
- `.env`、`data/`、`.venv/` 已加入 `.gitignore`
- `data/notes.md` 可能包含隐私内容，默认不会上传

## Docs

- [需求文档](docs/brief-requirements.md)
- [实施方案](docs/implementation-plan.md)
- [设计文档](docs/design-overview.md)
- [GitHub 发布指南](docs/github-publish-guide.md)

