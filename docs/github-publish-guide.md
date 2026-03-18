# GitHub 开源发布指南

## 1. 发布前检查

发布前先确认以下文件不会上传敏感信息：

1. `.env`
2. `.env.*`
3. `data/`
4. `.venv/`

当前项目已经在 `.gitignore` 中忽略这些内容。

## 2. 初始化 Git 仓库

在项目根目录执行：

```bash
git init
```

## 3. 检查忽略规则

执行：

```bash
git status --short
```

确认以下内容不要出现在待提交列表中：

1. `.env`
2. `data/notes.md`
3. `.venv/`

如果这些文件没有出现在 `git status` 中，说明忽略规则生效。

## 4. 首次提交

执行：

```bash
git add .
git commit -m "Initial open source release"
```

## 5. 在 GitHub 创建仓库

1. 打开 GitHub
2. 点击 `New repository`
3. 仓库名称建议使用 `feishu-voice-input-sync`
4. 选择 `Public`
5. 不要勾选自动生成 `README`、`.gitignore`、`LICENSE`

创建完成后，GitHub 会给你一个仓库地址。

## 6. 绑定远程仓库并推送

假设你的仓库地址是：

```bash
https://github.com/<your-name>/feishu-voice-input-sync.git
```

执行：

```bash
git remote add origin https://github.com/<your-name>/feishu-voice-input-sync.git
git branch -M main
git push -u origin main
```

## 7. 发布后自查

推送完成后，在 GitHub 页面确认：

1. 没有 `.env`
2. 没有 `data/notes.md`
3. 没有 `.venv/`
4. 有 `.env.example`
5. 有 `README.md`
6. 有 `docs/`

## 8. 可选增强

开源前你还可以补这些内容：

1. `LICENSE`
2. `CHANGELOG.md`
3. GitHub Topics
4. Release 页面说明

## 9. 如果误传了敏感文件

如果只是 `git add` 了但还没提交：

```bash
git restore --staged .env
```

如果已经提交但还没推送：

```bash
git rm --cached .env
git commit -m "Remove sensitive env file"
```

如果已经推送到公开仓库：

1. 立刻删除该文件并重新提交
2. 立即更换飞书 `App Secret`
3. 视情况清理 Git 历史

