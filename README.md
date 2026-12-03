# 抖音直链解析

将抖音分享口令、短链或完整视频链接转换为可交给 Agent 的 MP4 直链。只发起 HTTP 请求，不启动浏览器、不下载视频，也不保存账号或 Cookie。

## 单文件程序

Gitee Release 优先、GitHub Releases 兜底，提供 Windows x64、macOS ARM64、macOS Intel 和 Linux x64 版本。员工电脑无需安装 Python。

```bash
# macOS / Linux
./douyin-resolver "抖音分享口令或链接"
./douyin-resolver "抖音分享口令或链接" --url-only
./douyin-resolver status
```

```bat
REM Windows CMD
douyin-resolver.exe "抖音分享口令或链接"
douyin-resolver.exe "抖音分享口令或链接" --url-only
douyin-resolver.exe status
```

默认输出 JSON：

```json
{
  "status": "success",
  "video_id": "...",
  "title": "...",
  "direct_url": "https://...",
  "duration_seconds": 30.208,
  "width": 576,
  "height": 1024,
  "request_headers": {
    "User-Agent": "...",
    "Referer": "https://www.douyin.com/"
  }
}
```

直链带时效签名，应立即使用。图文、已删除或非公开作品可能无法解析。

## 企业 WorkBuddy Skill

`skills/douyin-script-sop/SKILL.md` 是可直接粘贴到企业技能提示词中的完整流程，包含抖音链接解析和原有视频脚本 SOP。`skills/douyin-direct-link/SKILL.md` 是仅供其他 Agent 复用的独立直链解析技能。

Agent 通过命令行工具检查员工电脑上的程序；仅在缺失时从固定 `v1.0.0` Release 下载对应二进制，校验 SHA-256 后安装到员工用户目录。无需 Python、连接器、公司服务器或环境变量。

企业 Agent 必须允许命令行/Bash 工具。首次下载需要访问 GitHub Releases，日常解析需要访问抖音接口和视频 CDN。

发布新版本时，更新 `douyin_resolver.py` 的版本、Skill 版本和其中的 Release 下载标签，再创建同名 Git 标签。GitHub Actions 会运行测试并构建所有平台文件。

## 本地开发

```bash
python3 -m pip install requests
python3 -m unittest douyin_resolver_test.py
python3 douyin_resolver.py "抖音分享口令或链接"
```

## 构建

```bash
python3 -m pip install pyinstaller requests
pyinstaller --noconfirm --clean --onefile --noupx --name douyin-resolver douyin_resolver.py
```

请仅处理有权访问和使用的内容，并遵守适用法律、平台规则及版权要求。
