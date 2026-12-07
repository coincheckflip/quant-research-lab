# collect_before_monitor.ps1 — 모니터 켜기 전에 수집·업로드를 먼저 한다 (2026-10-13)
# run_monitor_windows.bat 이 부른다. 오늘 이미 업로드가 끝났으면(아침 09:30 자동 실행 등) 건너뛴다.
# 수집이 15분 넘게 걸리거나 실패해도 모니터는 그대로 켜진다.
$ErrorActionPreference = "Continue"
$sdir = Split-Path -Parent $MyInvocation.MyCommand.Path
$log = Join-Path $sdir "daily_collect.log"
$today = Get-Date -Format "yyyy-MM-dd"

if ((Test-Path $log) -and (Select-String -LiteralPath $log -Pattern ("^\[" + $today + " .*push 완료") -Encoding UTF8 -Quiet)) {
    Write-Host "[1/2] 오늘 수집·업로드는 이미 끝났습니다 — 건너뜀" -ForegroundColor DarkGray
    exit 0
}

Write-Host "[1/2] 수집 → 클라우드 결과 합치기 → 업로드 중... (보통 1~5분, 창을 닫지 마세요)" -ForegroundColor Cyan
$script = Join-Path $sdir "daily_collect.ps1"
$p = Start-Process powershell.exe -ArgumentList @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "`"$script`"") -NoNewWindow -PassThru
if (-not $p.WaitForExit(15 * 60 * 1000)) {
    try { $p.Kill() } catch {}
    Write-Host "수집이 15분을 넘겨 중단했습니다 — 모니터는 그대로 켭니다 (daily_collect.log 확인)" -ForegroundColor Yellow
    exit 0
}
if (Select-String -LiteralPath $log -Pattern ("^\[" + $today + " .*push 완료") -Encoding UTF8 -Quiet) {
    Write-Host "[1/2] 수집·업로드 완료" -ForegroundColor Green
} else {
    Write-Host "[1/2] 업로드가 확인되지 않았습니다 — 모니터는 그대로 켭니다 (daily_collect.log 확인)" -ForegroundColor Yellow
}
exit 0
