# backfill_2y.ps1 — 한 번만 실행: 반도체 대형주·지수 ETF 1분봉 2년치(730일) 받기. 1~3시간 걸릴 수 있음.
# 실시간 모니터(soxl_monitor.py)는 꺼 두고 실행 (토스 토큰이 계정당 하나).
$desk = [Environment]::GetFolderPath("Desktop")
$sdir = Join-Path $desk "SOXL_연구"
$py = Join-Path $env:LOCALAPPDATA "Python\pythoncore-3.14-64\python.exe"
if (-not (Test-Path $py)) { $py = "python" }
Set-Location -LiteralPath $sdir
& $py toss_soxl_collect.py --symbols QQQ NVDA AMD AVGO TSM MU SOXX SOXL --days 730
Write-Host ""
Write-Host "끝. 이어서 daily_collect.ps1 을 한 번 실행하면 클라우드로 올라갑니다." -ForegroundColor Green
Read-Host "Enter 를 누르면 닫힘"
