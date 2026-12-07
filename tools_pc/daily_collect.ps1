# daily_collect.ps1 — 매일 아침 자동 실행: 새 1분봉 수집 → 클라우드 결과 합치기 → GitHub 올리기 (질문 없음)
# 등록은 register_daily.ps1 로 한 번만. 기록: SOXL_연구\daily_collect.log
$ErrorActionPreference = "Continue"
$desk = [Environment]::GetFolderPath("Desktop")
$kdir = Join-Path $desk "클로드"
$sdir = Join-Path $desk "SOXL_연구"
$repo = Join-Path $desk "SOXL_cloud"
$log = Join-Path $sdir "daily_collect.log"
$py = Join-Path $env:LOCALAPPDATA "Python\pythoncore-3.14-64\python.exe"
if (-not (Test-Path $py)) { $py = "python" }
function L($m) { $s = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $m; Add-Content -LiteralPath $log -Value $s -Encoding UTF8; Write-Host $s }

L "시작"
$env:PYTHONIOENCODING = "utf-8"
# 1) 수집 (토스 토큰은 계정당 하나 — 실시간 모니터가 켜져 있으면 실패할 수 있음)
$col = @((Join-Path $sdir "toss_soxl_collect.py"), (Join-Path $kdir "toss_soxl_collect.py")) | Where-Object { Test-Path $_ } | Select-Object -First 1   # 2026-10-06: SOXL_연구 우선 (.env 가 여기 있음)
if ($col) {
    Push-Location (Split-Path $col)
    $out = & $py $col --symbols SOXL QQQ NVDA AMD AVGO TSM MU SOXX USO TLT IEF UUP 2>&1 | Out-String
    $code = $LASTEXITCODE
    Pop-Location
    Add-Content -LiteralPath $log -Value $out -Encoding UTF8
    if ($code -ne 0) { L "수집기 오류(코드 $code) — 403 이면 토스 허용 IP 확인. 수집 없이 계속" } else { L "수집 완료" }
} else { L "수집기를 찾지 못함" }

# 2) 최신 CSV 맞추기
foreach ($f in "SOXL_1m.csv", "QQQ_1m.csv", "NVDA_1m.csv", "AMD_1m.csv", "AVGO_1m.csv", "TSM_1m.csv", "MU_1m.csv", "SOXX_1m.csv", "USO_1m.csv", "TLT_1m.csv", "IEF_1m.csv", "UUP_1m.csv") {
    $cands = @((Join-Path $kdir "toss_data\soxl_lab\$f"), (Join-Path $sdir "toss_data\soxl_lab\$f"), (Join-Path $repo "toss_data\soxl_lab\$f")) | Where-Object { Test-Path $_ }
    if (-not $cands) { continue }
    $best = $cands | Sort-Object { (Get-Item -LiteralPath $_).Length } -Descending | Select-Object -First 1
    foreach ($d in @((Join-Path $sdir "toss_data\soxl_lab"), (Join-Path $repo "toss_data\soxl_lab"))) {
        $t = Join-Path $d $f
        if ((Test-Path $d) -and ($t -ne $best)) { Copy-Item -LiteralPath $best -Destination $t -Force }
    }
}
L "CSV 맞춤"

# 2-1) 외부 데이터(VIX 등 일봉 + SOXL 옵션 스냅샷) — 무료 yfinance
$ext = Join-Path $sdir "ext_collect.py"
if (Test-Path $ext) {
    $o2 = & $py $ext --repo $repo 2>&1 | Out-String
    Add-Content -LiteralPath $log -Value $o2 -Encoding UTF8
    L "외부 데이터 수집 끝"
}

# 3) 클라우드 결과 합치기 + 올리기
Set-Location -LiteralPath $repo
git checkout main 2>&1 | Out-Null
git fetch origin --prune 2>&1 | Out-Null
git merge --ff-only origin/main 2>&1 | Out-Null
$br = git for-each-ref --sort=-committerdate --format="%(refname:short)" refs/remotes/origin/claude | Select-Object -First 1
if ($br) {
    git merge --no-edit $br 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) { git merge --abort 2>&1 | Out-Null; L "클라우드 브랜치 $br 합치기 충돌 — 건너뜀 (continue_research.ps1 로 확인)" } else { L "클라우드 브랜치 합침: $br" }
}
git add -A 2>&1 | Out-Null
git commit -m "daily 1m data $(Get-Date -Format 'yyyy-MM-dd')" 2>&1 | Out-Null
git push origin main 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) { L "push 실패" } else { L "push 완료" }
L "끝"
