# merge_finish.ps1 — PC(v2) 와 클라우드(v2~v4) 를 클로드가 합친 v5 로 정리하고 올리기
$desk = [Environment]::GetFolderPath("Desktop")
$repo = Join-Path $desk "SOXL_cloud"
Set-Location -LiteralPath $repo
git add -A research CLAUDE.md
git commit -m "v5: PC v2 + cloud v2-v4 merged by setup session" | Out-Null
git fetch origin --prune 2>&1 | Out-Null
$br = git for-each-ref --sort=-committerdate --format="%(refname:short)" refs/remotes/origin/claude | Select-Object -First 1
git merge -s ours --no-edit $br -m "merge $br (resolved as v5)"
git push origin main
if ($LASTEXITCODE -eq 0) { Write-Host "완료: v5 로 합쳐서 올렸습니다." -ForegroundColor Green } else { Write-Host "push 실패 — 화면을 캡처해 클로드에게 보여 주세요." -ForegroundColor Red }
