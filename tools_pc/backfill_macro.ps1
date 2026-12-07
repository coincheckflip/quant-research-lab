# backfill_macro.ps1 — 한 번만: 원유·국채·달러 ETF 1분봉 2년치 (USO·TLT·IEF·UUP). 1~2시간.
# 실시간 모니터는 꺼 두고 실행 (토스 토큰이 계정당 하나).
$desk = [Environment]::GetFolderPath("Desktop")
$sdir = Join-Path $desk "SOXL_연구"
$py = Join-Path $env:LOCALAPPDATA "Python\pythoncore-3.14-64\python.exe"
if (-not (Test-Path $py)) { $py = "python" }
Set-Location -LiteralPath $sdir
& $py toss_soxl_collect.py --symbols USO TLT IEF UUP --days 730
$repo = Join-Path $desk "SOXL_cloud\toss_data\soxl_lab"
foreach ($f in "USO_1m.csv", "TLT_1m.csv", "IEF_1m.csv", "UUP_1m.csv") {
    $src = Join-Path $sdir "toss_data\soxl_lab\$f"
    if (Test-Path $src) { Copy-Item -LiteralPath $src -Destination (Join-Path $repo $f) -Force }
}
Write-Host ""
Write-Host "끝. 이어서 push_now.ps1 을 실행하면 클라우드로 올라갑니다." -ForegroundColor Green
