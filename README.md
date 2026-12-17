# 在浙学课程助手 · zjooc-study

一个面向 [在浙学（ZJOOC）](https://www.zjooc.cn/) 的中文 Codex Skill。给出课程目录链接后，可以核对已记录的学习时长，从第一节未完成的视频继续。也可以单独处理章节测验和课程讨论。

**播放器走到了结尾，平台可能还没记满。** 脚本通过两个独立标签分别读取播放状态和成绩详情。平台自动换节时，仍按上一节的标题复查记录。两次复查都未记满就停止，避免跳过缺口。

| 任务 | 处理方式 | 核对依据 |
| --- | --- | --- |
| 课程视频 | Python 脚本逐节播放，跳过已完成项，支持指定范围 | 成绩详情中的已记录时长与总时长 |
| 章节测验 | Codex 按页面规则和用户授权逐题处理 | 已选项、暂存提示或实际判分 |
| 课程讨论 | Codex 起草、查重，获授权后发布 | “我的”列表中的标题、正文和审核状态 |

## 安装

适用 Windows x64、Microsoft Edge、Python 3.10+ 和能执行本地命令的 Codex。Python 脚本仅使用标准库。

1. 从 [agent-browser 官方发行页](https://github.com/vercel-labs/agent-browser/releases) 获取 Windows 原生可执行文件。将其命名为 `agent-browser.exe` 加入 PATH，或把环境变量 `AGENT_BROWSER_BIN` 指向其绝对路径。使用 npm 安装时，需要指向实际的 exe 文件。
2. 下载本仓库并解压。在含有本文件的目录打开 PowerShell，执行下列命令。已有同名 Skill 时先检查版本，避免覆盖。

```powershell
$root = Join-Path $HOME '.agents\skills'
$target = Join-Path $root 'zjooc-study'
if (Test-Path -LiteralPath $target) { throw '已存在同名 Skill' }
New-Item -ItemType Directory -Force -Path $root | Out-Null
Copy-Item -LiteralPath '.\skills\zjooc-study' -Destination $target -Recurse
```

3. 重新启动 Codex，输入 `$zjooc-study` 选择技能。首次使用时在专用 Edge 窗口自行完成登录和验证码。请勿在对话里粘贴密码或 Cookie。

## 用法

将示例中的“课程链接”替换为自己的课程目录地址。

> $zjooc-study 课程链接。先核对学习记录，从第一节未完成的视频继续，定期检查成绩详情。不要操作测验和讨论。

> $zjooc-study 课程链接。查看哪些测验还没完成，列出计时和重试规则，先不要开始答题。

> $zjooc-study 课程链接。结合第二章内容拟两篇不同主题的讨论稿，先给我看，不要发布。

## 适用条件

- 仅在获授权且符合课程规则时使用。身份验证和要求本人完成的环节由本人操作。Skill 不修改平台记录，不承诺计分或满分。
- 视频脚本要求目录中的三级条目全是视频，标题唯一，和成绩表顺序一致。页面不匹配时改用人工核对。脚本不会读取浏览器日常资料目录，按 [操作说明](skills/zjooc-study/SKILL.md) 为它指定单独的目录。
- 保持电脑联网、唤醒和 Edge 窗口可见。后台是否计时取决于课程。退出脚本时检查播放器是否仍在播放。登录信息、日志和截图应留在本机的仓库外。
- 在仓库根目录运行 `python -m unittest -v` 可执行离线测试。测试使用模拟数据，不会访问课程。开发时以 agent-browser 0.42.0 和 Edge 在本地样例页验证了中文快照、点击、标签创建与表格读取。不同课程的页面结构可能不同。

## 许可

本项目采用 [MIT 许可证](LICENSE)。[agent-browser](https://github.com/vercel-labs/agent-browser) 为单独安装的外部依赖。仓库不包含课程资料、题库、浏览器二进制文件或个人学习记录。
