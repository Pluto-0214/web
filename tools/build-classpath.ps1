# 生成离线运行用的 classpath.txt
# 用法：
#   .\tools\build-classpath.ps1                       # 用 PATH 里的 mvn
#   .\tools\build-classpath.ps1 -Mvn "D:\...\mvn.cmd" # 用 IDEA 自带 Maven
#
# 原理：mvn -X test-compile 的调试日志里会打印 "(f) testPath = [ ... ]"，
#       其中包含 compile + runtime 作用域的全部 jar，
#       把它抠出来写成 target\classpath.txt，之后就能用
#       java -cp (Get-Content target\classpath.txt -Raw) 启动，完全不需要联网。

param(
    [string]$Mvn = "mvn",
    [string]$Repo = ""
)

$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$log = Join-Path $root "target\mvn-debug.log"

Write-Host "==> 编译并收集 classpath ..." -ForegroundColor Cyan
$mvnArgs = @("-o", "-B", "-X", "-DskipTests", "test-compile")
if ($Repo) { $mvnArgs += "-Dmaven.repo.local=$Repo" }

Push-Location $root
try {
    & $Mvn @mvnArgs 2>&1 | Tee-Object -FilePath $log | Out-Null
} finally {
    Pop-Location
}

$line = (Get-Content $log | Select-String -Pattern "\(f\) testPath = \[" | Select-Object -First 1).Line
if (-not $line) {
    Write-Error "没找到 testPath，请检查 Maven 是否执行成功（日志：$log）"
}

$inner = $line.Substring($line.IndexOf("testPath = ") + 11).Trim().TrimStart("[").TrimEnd("]")
$jars = $inner -split ",\s*" | ForEach-Object { $_.Trim() } | Where-Object { $_ -like "*.jar" }
$entries = @((Join-Path $root "target\classes")) + $jars

$cp = $entries -join ";"
$outFile = Join-Path $root "target\classpath.txt"
[System.IO.File]::WriteAllText($outFile, $cp, (New-Object System.Text.UTF8Encoding($false)))

Write-Host "==> 已写入 $outFile（$($entries.Count) 个条目）" -ForegroundColor Green
Write-Host "    启动命令：" -ForegroundColor Gray
Write-Host '    java -cp (Get-Content target\classpath.txt -Raw) com.yunorange.edu.EduAffairsApplication' -ForegroundColor Gray
