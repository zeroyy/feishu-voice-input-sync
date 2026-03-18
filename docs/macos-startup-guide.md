# macOS 启动指南

## 推荐方案

如果你开启了自动填充，最推荐使用 `zsh` 启动脚本或 `.command` 双击启动，原因是：

1. 更接近你在 VS Code 中验证通过的运行方式
2. 更容易复用 VS Code / Terminal 已有的辅助功能权限
3. 不需要单独处理 helper app 权限
4. 启停更直观

## 方案对比

### 1. `zsh` 后台脚本

适合：

- 开启自动填充
- 希望保留和 VS Code / Terminal 接近的权限模型
- 希望简单启动和停止

对应脚本：

- `scripts/start_background.zsh`
- `scripts/stop_background.zsh`
- `scripts/status_background.zsh`

### 2. `.command` 双击启动

适合：

- 希望像普通 Mac 工具一样双击启动
- 不想每次进 VS Code 手动敲命令

对应文件：

- `start_sync.command`
- `stop_sync.command`
- `status_sync.command`

### 3. `launchd` 常驻服务

适合：

- 不依赖自动填充
- 只需要监听消息、写 Markdown、更新剪贴板

对应脚本：

- `scripts/install_launch_agent.sh`
- `scripts/uninstall_launch_agent.sh`
- `scripts/launch_agent_status.sh`

### 4. shell alias

适合：

- 个人习惯性简化命令

示例：

```zsh
alias feishu-sync="/绝对路径/feishu_voice_input/bin/feishu-voice-input-sync"
```

## 使用 `zsh` 后台脚本

### 启动

在项目根目录执行：

```zsh
./scripts/start_background.zsh
```

### 查看状态

```zsh
./scripts/status_background.zsh
```

### 停止

```zsh
./scripts/stop_background.zsh
```

### 双击启动

可以直接双击这些文件：

- `start_sync.command`
- `stop_sync.command`
- `status_sync.command`

## 使用 `launchd`

### 安装

在项目根目录执行：

```bash
./scripts/install_launch_agent.sh
```

安装后效果：

1. 生成 `~/Library/LaunchAgents/com.feishu.voice-input-sync.plist`
2. 登录后自动启动
3. 进程异常退出后自动重启

### 查看状态

```bash
./scripts/launch_agent_status.sh
```

### 查看日志

```bash
tail -f ~/Library/Logs/FeishuVoiceInputSync/launchd.stdout.log
tail -f ~/Library/Logs/FeishuVoiceInputSync/launchd.stderr.log
```

### 卸载

```bash
./scripts/uninstall_launch_agent.sh
```

## 注意事项

1. 如果你启用了自动填充，建议从 VS Code、Terminal 或 iTerm 这类已授予辅助功能权限的应用中启动
2. `launchd` 模式下看不到交互式终端输出，也更容易遇到自动填充权限差异
3. 修改 `.env` 后，脚本模式下重启进程即可；`launchd` 模式下需要重新加载服务

## 修改配置后的重载方式

```bash
./scripts/uninstall_launch_agent.sh
./scripts/install_launch_agent.sh
```

## zsh alias

如果你平时主要用 `zsh`，可以把快捷命令写进 `~/.zshrc`：

```zsh
echo 'alias feishu-sync="/绝对路径/feishu_voice_input/bin/feishu-voice-input-sync"' >> ~/.zshrc
source ~/.zshrc
```

之后就能直接运行：

```zsh
feishu-sync
```
