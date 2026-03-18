# 设计文档

## 1. 目标

本项目的目标是打通以下最小闭环：

1. 用户在飞书中发送语音转文字后的文本消息。
2. 飞书应用通过长连接接收消息事件。
3. 本地程序解析文本内容。
4. 程序将消息追加写入本地 Markdown。
5. 程序将最新一条消息正文写入 macOS 剪贴板。
6. 在启用自动填充时，将最新消息注入当前有焦点的输入框。

## 2. 设计原则

1. 优先可用，先实现单机场景闭环。
2. 优先使用飞书官方能力，不做客户端自动化。
3. 优先保证 Markdown 落盘成功，再处理剪贴板同步。
4. 自动填充必须可配置，并带有限流保护。
5. 配置简单，便于个人开发和本地调试。

## 3. 总体架构

系统由 5 个核心部分组成：

1. 配置层
   - 从 `.env` 读取飞书凭证和本地输出路径
2. 飞书接入层
   - 使用 `lark-oapi` SDK 建立长连接
   - 监听 `im.message.receive_v1`
3. 存储层
   - 将文本消息以追加模式写入 Markdown
4. 本地集成层
   - 使用 `pbcopy` 更新 macOS 剪贴板
5. 自动填充层
   - 使用 `osascript` 将最新消息粘贴到当前焦点输入框
   - 通过限流保护避免高频注入

## 4. 数据流

```text
Feishu Message
  -> Long Connection Event
  -> Message Filter
  -> Text Extraction
  -> Markdown Append
  -> Clipboard Update
  -> Optional Auto Fill
```

## 5. 关键模块

### 5.1 `AppConfig`

职责：

- 加载环境变量
- 校验必要配置项
- 暴露统一配置对象

关键字段：

- `FEISHU_APP_ID`
- `FEISHU_APP_SECRET`
- `OUTPUT_MD_PATH`
- `TARGET_CHAT_ID`
- `LOG_LEVEL`
- `ENABLE_AUTO_FILL`
- `AUTO_FILL_MAX_CHARS`
- `AUTO_FILL_RATE_PER_SECOND`
- `AUTO_FILL_RATE_PER_MINUTE`
- `AUTO_FILL_BLACKLIST_APPS`

### 5.2 `FeishuMessageSyncApp`

职责：

- 注册飞书事件处理器
- 过滤和解析接收到的消息
- 调用 Markdown 和剪贴板写入逻辑

处理规则：

1. 忽略空事件
2. 忽略重复消息
3. 若设置了 `TARGET_CHAT_ID`，忽略其他会话
4. 仅处理 `text` 类型消息

### 5.3 `MarkdownAppender`

职责：

- 自动创建输出目录
- 按日期分组写入 Markdown
- 始终以追加方式保存内容

默认格式：

```md
## YYYY-MM-DD

- HH:MM:SS
  message text
```

### 5.4 `ClipboardWriter`

职责：

- 调用 macOS `pbcopy`
- 将最新一条消息正文写入剪贴板

容错策略：

- 剪贴板失败只记日志
- 不影响 Markdown 落盘

### 5.5 `FocusedInputAutoFiller`

职责：

- 在自动填充开启时，将新消息发送到当前有焦点的输入框
- 对自动填充频率做限流
- 控制单次自动填充最大字符数

实现方式：

1. 临时将截断后的文本写入剪贴板
2. 读取当前前台应用名称
3. 若命中黑名单应用则跳过
4. 调用 `osascript` 模拟 `Cmd+V`
5. 尝试恢复原始剪贴板内容

限制策略：

- 同一秒最多 3 次
- 同一分钟最多 10 次
- 单次最多 512 个字符
- 默认跳过 `Feishu`、`Lark`、`飞书`

## 6. 事件处理流程

收到 `im.message.receive_v1` 后：

1. 读取 `event.message`
2. 提取 `message_id`、`chat_id`、`chat_type`、`message_type`、`content`、`create_time`
3. 将 `content` 解析为 JSON，并读取 `text`
4. 将消息按时间写入 Markdown
5. 将 `text` 写入剪贴板
6. 若开启自动填充，则按限流规则注入当前焦点输入框

## 7. 配置与安全

1. 敏感信息只放在 `.env`
2. `.env` 与 `.env.*` 已加入 `.gitignore`
3. `data/` 默认忽略，避免误传个人记录
4. 公开仓库只保留 `.env.example`
5. 自动填充依赖 macOS `Accessibility` 权限
6. 自动填充默认使用应用黑名单避免在飞书中形成回灌
7. 自动填充是否可用，与“由哪个宿主应用启动程序”直接相关

## 8. 当前范围与限制

当前版本：

1. 仅支持 macOS
2. 仅支持文本消息
3. 剪贴板依赖 `pbcopy`
4. 自动填充依赖 `osascript` 和系统辅助功能权限
5. 未实现历史补拉与断点恢复
6. 未实现 GUI，仅提供命令行运行方式

## 9. 后续可扩展方向

1. 支持自动打开 Markdown 文件
2. 支持更多消息格式
3. 增加 SQLite 去重和持久化状态
4. 增加日志文件输出
5. 支持按应用白名单控制自动填充
6. 支持打包为 macOS 后台常驻服务
