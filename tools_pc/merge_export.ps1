# merge_export.ps1 — 클라우드 브랜치와 PC 의 차이를 파일로 꺼내기 (읽기만, 아무것도 바꾸지 않음)
$desk = [Environment]::GetFolderPath("Desktop")
$repo = Join-Path $desk "SOXL_cloud"
$out = Join-Path $desk "SOXL_연구\_merge"
Set-Location -LiteralPath $repo
git fetch origin --prune 2>&1 | Out-Null
$br = git for-each-ref --sort=-committerdate --format="%(refname:short)" refs/remotes/origin/claude | Select-Object -First 1
if (Test-Path $out) { Remove-Item -Recurse -Force $out }
New-Item -ItemType Directory -Path $out | Out-Null
$base = git merge-base HEAD $br
"branch=$br" | Out-File (Join-Path $out "info.txt") -Encoding utf8
"base=$base" | Out-File (Join-Path $out "info.txt") -Encoding utf8 -Append
git log --oneline "HEAD..$br" | Out-File (Join-Path $out "cloud_log.txt") -Encoding utf8
git status --short | Out-File (Join-Path $out "pc_status.txt") -Encoding utf8
$files = git diff --name-only $base $br -- research CLAUDE.md
$files | Out-File (Join-Path $out "cloud_files.txt") -Encoding utf8
foreach ($f in $files) {
    if ($f -like "*.csv" -or $f -like "*.npz" -or $f -like "*_cache*") { continue }
    $dst = Join-Path $out ("cloud\" + $f.Replace("/", "\"))
    New-Item -ItemType Directory -Force -Path (Split-Path $dst) | Out-Null
    cmd /c "git show ${br}:$f > `"$dst`" 2>nul"
    $dst2 = Join-Path $out ("base\" + $f.Replace("/", "\"))
    New-Item -ItemType Directory -Force -Path (Split-Path $dst2) | Out-Null
    cmd /c "git show ${base}:$f > `"$dst2`" 2>nul"
}
Write-Host "끝: $out ($($files.Count)개 파일). 클로드에게 '꺼냈어' 라고 말해 주세요." -ForegroundColor Green
