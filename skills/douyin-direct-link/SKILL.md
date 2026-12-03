---
name: douyin-direct-link
description: 用户发送抖音链接并要求分析、提取或处理视频时，先在员工本机获取 MP4 直链。
version: 1.0.0
author: ckyja111
---

# 抖音直链解析

用户发送抖音分享口令、`v.douyin.com` 短链或 `douyin.com/video/...` 链接时，使用本技能取得视频直链，再继续执行用户要求的视频分析。不要启动浏览器，不要默认下载完整视频。

## 本地程序

程序已经编译好，员工电脑不需要 Python、pip、Git、Node.js 或公司服务器。禁止执行 `git clone`、`pip install`、`npm install`、`sudo`，禁止使用 `curl ... | bash`。不需要填写任何环境变量。

程序位置：

- macOS / Linux：`$HOME/.douyin-direct-link/bin/douyin-resolver`
- Windows：`%USERPROFILE%\.douyin-direct-link\bin\douyin-resolver.exe`

每次使用前先用 Bash/命令行工具执行 `status`。如果返回 JSON 且 `status=ready`，直接解析，不得重复安装：

```bash
"$HOME/.douyin-direct-link/bin/douyin-resolver" status
```

Windows 使用 PowerShell：

```powershell
& "$env:USERPROFILE\.douyin-direct-link\bin\douyin-resolver.exe" status
```

## 仅在程序缺失时安装一次

只能从以下两个固定 Release 下载，不得改用 `latest`、`main` 或其他第三方地址。始终先使用 Gitee，失败后才使用 GitHub：

1. `https://gitee.com/klbbxss/douyin-direct-link/releases/download/v1.0.0/`
2. `https://github.com/ckyja111/douyin-direct-link/releases/download/v1.0.0/`

macOS / Linux 将下面命令作为一个整体执行：

```bash
set -e
case "$(uname -s):$(uname -m)" in
  Darwin:arm64) asset=douyin-resolver-darwin-arm64 ;;
  Darwin:x86_64) asset=douyin-resolver-darwin-x64 ;;
  Linux:x86_64) asset=douyin-resolver-linux-x64 ;;
  *) echo "不支持的操作系统或架构"; exit 1 ;;
esac
target="$HOME/.douyin-direct-link/bin/douyin-resolver"
mkdir -p "$(dirname "$target")"
install_from() {
  base="$1"
  tmp="$target.download"
  rm -f "$tmp" "$tmp.sha256"
  if ! curl -fL "$base/$asset" -o "$tmp" || ! curl -fL "$base/$asset.sha256" -o "$tmp.sha256"; then
    rm -f "$tmp" "$tmp.sha256"
    return 1
  fi
  expected=$(awk '{print $1}' "$tmp.sha256")
  if [ "$(uname -s)" = "Darwin" ]; then
    actual=$(shasum -a 256 "$tmp" | awk '{print $1}')
  else
    actual=$(sha256sum "$tmp" | awk '{print $1}')
  fi
  if [ "$expected" != "$actual" ]; then
    rm -f "$tmp" "$tmp.sha256"
    return 1
  fi
  chmod +x "$tmp" && mv -f "$tmp" "$target" && rm -f "$tmp.sha256"
}
if ! install_from "https://gitee.com/klbbxss/douyin-direct-link/releases/download/v1.0.0"; then
  echo "Gitee 下载失败，尝试 GitHub 兜底"
  if ! install_from "https://github.com/ckyja111/douyin-direct-link/releases/download/v1.0.0"; then
    echo "两个下载源均失败"
    exit 1
  fi
fi
"$target" status
```

Windows 在 PowerShell 中将下面命令作为一个整体执行：

```powershell
$ErrorActionPreference = 'Stop'
$d = "$env:USERPROFILE\.douyin-direct-link\bin"
$t = "$d\douyin-resolver.exe"
New-Item -ItemType Directory -Force -Path $d | Out-Null
function Install-Resolver([string]$Base) {
  $p = "$t.download"
  $u = "$Base/douyin-resolver-windows-x64.exe"
  Remove-Item $p,"$p.sha256" -Force -ErrorAction SilentlyContinue
  Invoke-WebRequest -UseBasicParsing -Uri $u -OutFile $p
  Invoke-WebRequest -UseBasicParsing -Uri "$u.sha256" -OutFile "$p.sha256"
  $expected = (Get-Content "$p.sha256").Split(' ')[0].ToLower()
  $actual = (Get-FileHash $p -Algorithm SHA256).Hash.ToLower()
  if ($expected -ne $actual) { throw '二进制校验失败' }
  Move-Item $p $t -Force
  Remove-Item "$p.sha256" -Force
}
try {
  Install-Resolver 'https://gitee.com/klbbxss/douyin-direct-link/releases/download/v1.0.0'
} catch {
  Write-Warning "Gitee 下载失败，尝试 GitHub 兜底：$($_.Exception.Message)"
  Install-Resolver 'https://github.com/ckyja111/douyin-direct-link/releases/download/v1.0.0'
}
& $t status
```

安装失败时报告具体网络和系统错误并停止，不安装其他运行时，不尝试第三方解析服务。

## 解析并分析

macOS / Linux：

```bash
"$HOME/.douyin-direct-link/bin/douyin-resolver" "<用户发送的完整分享文本或链接>"
```

Windows PowerShell：

```powershell
& "$env:USERPROFILE\.douyin-direct-link\bin\douyin-resolver.exe" "<用户发送的完整分享文本或链接>"
```

读取输出 JSON 中的 `status`、`direct_url`、`request_headers`、`title`、`video_id` 和 `duration_seconds`。成功后立即把 `direct_url` 和 `request_headers` 交给视频分析流程，避免签名链接过期。读取视频时必须同时携带 `request_headers`，部分 CDN 会拒绝工具的默认 User-Agent。

如果用户只要直链，可在命令末尾添加 `--url-only`，此时只返回一行 URL。解析失败、作品删除、图文作品或非公开作品均不得伪造直链，如实说明原因。
