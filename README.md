# Feishu Voice Input Sync

`Feishu Voice Input Sync` 是一个运行在 macOS 上的小工具：监听飞书机器人可接收到的文本消息，把内容逐条追加到本地 Markdown 文件，并把最新一条正文同步到系统剪贴板。

## Features

- 通过飞书长连接接收 `im.message.receive_v1` 消息事件
- 仅处理文本消息，忽略非文本内容
- 按日期分组追加到本地 Markdown 文件
- 将最新一条消息正文写入 macOS 剪贴板
- 可选地把最新消息自动填充到当前有焦点的输入框
- 支持按固定 `chat_id` 过滤单个会话

## Project Structure

- `feishu_voice_input/`：程序主代码
- `docs/brief-requirements.md`：需求简述
- `docs/implementation-plan.md`：实施思路
- `docs/design-overview.md`：设计文档
- `CHANGELOG.md`：最终变更记录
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
ENABLE_AUTO_FILL=false
AUTO_FILL_MAX_CHARS=512
AUTO_FILL_RATE_PER_SECOND=3
AUTO_FILL_RATE_PER_MINUTE=10
AUTO_FILL_BLACKLIST_APPS=Feishu,Lark,飞书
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
- `ENABLE_AUTO_FILL`：是否自动把新消息填充到当前焦点输入框
- `AUTO_FILL_MAX_CHARS`：单次自动填充的最大字符数
- `AUTO_FILL_RATE_PER_SECOND`：每秒最多自动填充次数
- `AUTO_FILL_RATE_PER_MINUTE`：每分钟最多自动填充次数
- `AUTO_FILL_BLACKLIST_APPS`：自动填充黑名单应用，逗号分隔

## Output Example

```md
## 2026-03-18

- 23:18:10
  今天下午三点提醒我整理需求。
```

## Notes

- Markdown 落盘优先于剪贴板写入
- 自动填充依赖 macOS `Accessibility` 权限
- 自动填充默认关闭，开启前请确认当前焦点输入框会直接接收内容
- 默认会跳过前台为飞书的场景，避免消息再被回灌到飞书输入框
- `.env`、`data/`、`.venv/` 已加入 `.gitignore`
- `data/notes.md` 可能包含隐私内容，默认不会上传

## Docs

- [需求文档](docs/brief-requirements.md)
- [实施方案](docs/implementation-plan.md)
- [设计文档](docs/design-overview.md)
- [变更记录](CHANGELOG.md)
- [macOS 启动指南](docs/macos-startup-guide.md)
- [GitHub 发布指南](docs/github-publish-guide.md)

## Auto Fill

如果你希望新消息到达时，程序直接把内容填入当前有焦点的输入框：

1. 在 `.env` 中设置 `ENABLE_AUTO_FILL=true`
2. 根据需要调整：
   - `AUTO_FILL_MAX_CHARS`
   - `AUTO_FILL_RATE_PER_SECOND`
   - `AUTO_FILL_RATE_PER_MINUTE`
   - `AUTO_FILL_BLACKLIST_APPS`
3. 在 macOS 中给真正启动本程序的应用开启 `辅助功能` 权限
   例如：VS Code、Terminal、iTerm

当前默认规则：

- 同一条新消息会尝试自动填充一次
- 单次填充最多 512 个字符
- 每秒最多 3 次
- 每分钟最多 10 次
- 默认黑名单应用：`Feishu`、`Lark`、`飞书`
- 自动填充内部通过模拟粘贴完成，结束后会恢复原始剪贴板内容

## Startup Options

推荐优先级：

1. `start_sync.command` 双击启动
2. `scripts/start_background.zsh` 后台启动
3. `bin/feishu-voice-input-sync` 前台启动
4. shell alias

如果你依赖“自动填充到当前输入框”，推荐使用前 3 种方式，并从已获得辅助功能权限的应用中启动。
`launchd` 更适合只做“监听 + md + 剪贴板”，不推荐和自动填充一起使用。

后台启动：

```bash
./scripts/start_background.zsh
```

查看状态：

```bash
./scripts/status_background.zsh
```

停止：

```bash
./scripts/stop_background.zsh
```

如果你用的是 `zsh`，临时 alias 可以这样加到 `~/.zshrc`：

```zsh
echo 'alias feishu-sync="/绝对路径/feishu_voice_input/bin/feishu-voice-input-sync"' >> ~/.zshrc
source ~/.zshrc
```

双击启动：

- [start_sync.command](start_sync.command)
- [stop_sync.command](stop_sync.command)
- [status_sync.command](status_sync.command)
