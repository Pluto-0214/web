# 导出 Git 提交记录为 Markdown（可直接贴进设计报告或打印）
# 用法：.\tools\export-git-log.ps1
#       .\tools\export-git-log.ps1 -Out "docs/提交记录.md"

param(
    [string]$Out = "docs/提交记录.md"
)

$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Push-Location $root
try {
    $count = (git rev-list --count HEAD).Trim()
    $branch = (git rev-parse --abbrev-ref HEAD).Trim()
    $files = (git ls-files | Measure-Object).Count

    $rows = git log --date=format:'%Y-%m-%d %H:%M' --pretty=format:'%h|%ad|%an|%s' |
        ForEach-Object {
            $p = $_ -split '\|', 4
            $type = if ($p[3] -match '^(\w+)') { $matches[1] } else { '' }
            "| $($p[0]) | $($p[1]) | $($p[2]) | $type | $($p[3]) |"
        }

    $md = @()
    $md += "# Git 提交记录"
    $md += ""
    $md += "> 由 tools/export-git-log.ps1 自动生成，用于课程文档的「开发过程」佐证。"
    $md += ""
    $md += "- 当前分支：$branch"
    $md += "- 提交总数：$count"
    $md += "- 纳入版本管理的文件数：$files"
    $md += "- 导出时间：$(Get-Date -Format 'yyyy-MM-dd HH:mm')"
    $md += ""
    $md += "| 提交 | 时间 | 作者 | 类型 | 说明 |"
    $md += "| --- | --- | --- | --- | --- |"
    $md += $rows

    [System.IO.File]::WriteAllText((Join-Path $root $Out), ($md -join "`n"), (New-Object System.Text.UTF8Encoding($false)))
    Write-Host "已导出：$Out（$count 次提交，$files 个文件）" -ForegroundColor Green
} finally {
    Pop-Location
}
