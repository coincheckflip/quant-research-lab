# make_monitor_shortcut.ps1 — 바탕화면에 'SOXL 모니터' 바로가기 만들기 (한 번만 실행)
$sdir = Split-Path -Parent $MyInvocation.MyCommand.Path
$desk = [Environment]::GetFolderPath("Desktop")
$ws = New-Object -ComObject WScript.Shell
$lnk = $ws.CreateShortcut((Join-Path $desk "SOXL 모니터.lnk"))
$lnk.TargetPath = Join-Path $sdir "run_monitor_windows.bat"
$lnk.WorkingDirectory = $sdir
$lnk.IconLocation = (Join-Path $sdir "dash_web\soxl_monitor.ico") + ",0"
$lnk.Description = "수집·업로드 먼저 → SOXL 실시간 모니터"
$lnk.Save()
Write-Host "완료: 바탕화면에 'SOXL 모니터' 바로가기를 만들었습니다." -ForegroundColor Green
