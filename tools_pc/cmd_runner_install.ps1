# cmd_runner_install.ps1 — 명령 실행기를 지금 켜고, 윈도우 로그인 때마다 자동으로 켜지게 등록 (한 번만)
$sdir = Split-Path -Parent $MyInvocation.MyCommand.Path
$script = Join-Path $sdir "cmd_runner.ps1"
$startup = [Environment]::GetFolderPath("Startup")
$ws = New-Object -ComObject WScript.Shell
$lnk = $ws.CreateShortcut((Join-Path $startup "SOXL 명령 실행기.lnk"))
$lnk.TargetPath = "powershell.exe"
$lnk.Arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`""
$lnk.WorkingDirectory = $sdir
$lnk.WindowStyle = 7
$lnk.Save()
Start-Process powershell.exe -ArgumentList @("-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", "`"$script`"") -WindowStyle Hidden
Start-Sleep 6
$hb = Join-Path $sdir "cmd\heartbeat.txt"
if (Test-Path $hb) { Write-Host ("완료: 명령 실행기가 켜졌습니다 (마지막 신호 " + (Get-Content $hb) + "). 로그인할 때마다 자동으로 켜집니다.") -ForegroundColor Green }
else { Write-Host "실행기를 켰지만 아직 신호가 없습니다 — 10초 뒤 SOXL_연구\cmd\heartbeat.txt 가 생겼는지 확인" -ForegroundColor Yellow }
