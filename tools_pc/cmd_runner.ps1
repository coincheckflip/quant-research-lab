# cmd_runner.ps1 — 클로드가 넣은 요청 파일을 보고 "허용 목록"에 있는 명령만 실행 (2026-10-13)
# 요청: SOXL_연구\cmd\inbox\<id>.req  (내용 = 명령 이름 한 단어)
# 결과: SOXL_연구\cmd\outbox\<id>.txt   살아있음 표시: cmd\heartbeat.txt (5초마다)
# 목록에 없는 이름은 실행하지 않고 "거부"를 남긴다. 인자·임의 명령은 받지 않는다.
$ErrorActionPreference = "Continue"
$sdir = Split-Path -Parent $MyInvocation.MyCommand.Path
$desk = [Environment]::GetFolderPath("Desktop")
$repo = Join-Path $desk "SOXL_cloud"
$base = Join-Path $sdir "cmd"
$inbox = Join-Path $base "inbox"; $outbox = Join-Path $base "outbox"; $done = Join-Path $base "done"
foreach ($d in $base, $inbox, $outbox, $done) { New-Item -ItemType Directory -Force -Path $d | Out-Null }
$runlog = Join-Path $base "runner.log"

# 하나만 실행
$mtx = New-Object System.Threading.Mutex($false, "Local\SOXL_cmd_runner")
if (-not $mtx.WaitOne(0)) { exit 0 }

function RL($m) { Add-Content -LiteralPath $runlog -Value ("[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $m) -Encoding UTF8 }

function Run-Ps1($file, $minutes) {
    $o = Join-Path $env:TEMP "soxl_cmd_out.txt"; $e = Join-Path $env:TEMP "soxl_cmd_err.txt"
    Remove-Item $o, $e -ErrorAction SilentlyContinue
    $p = Start-Process powershell.exe -ArgumentList @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "`"$file`"") `
        -WorkingDirectory $sdir -WindowStyle Hidden -PassThru -RedirectStandardOutput $o -RedirectStandardError $e
    if (-not $p.WaitForExit($minutes * 60 * 1000)) { try { $p.Kill() } catch {}; $t = "시간 초과($minutes 분) — 중단함`n" } else { $t = "종료 코드: $($p.ExitCode)`n" }
    if (Test-Path $o) { $t += (Get-Content -LiteralPath $o -Raw -Encoding UTF8) }
    if (Test-Path $e) { $er = Get-Content -LiteralPath $e -Raw -Encoding UTF8; if ($er) { $t += "`n[오류 출력]`n" + $er } }
    return $t
}

function Do-Cmd($name) {
    switch ($name) {
        "ping"     { return "ok — runner 살아있음 " + (Get-Date -Format "yyyy-MM-dd HH:mm:ss") }
        "push"     { return Run-Ps1 (Join-Path $sdir "push_now.ps1") 10 }
        "collect"  { return Run-Ps1 (Join-Path $sdir "daily_collect.ps1") 20 }
        "dash_on"  {
            Start-Process -FilePath (Join-Path $sdir "대시보드 켜기(숨김).bat") -WorkingDirectory $sdir -WindowStyle Hidden
            Start-Sleep 4
            $ok = Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue
            if ($ok) { return "대시보드 켜짐 (포트 8765)" } else { return "켜기 시도함 — 아직 포트 8765 응답 없음 (dash\server.log 확인)" }
        }
        "dash_off" {
            $p = Start-Process -FilePath (Join-Path $sdir "대시보드 끄기.bat") -WorkingDirectory $sdir -WindowStyle Hidden -PassThru
            $null = $p.WaitForExit(30000)
            Start-Sleep 2
            if (Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue) { return "아직 켜져 있음" } else { return "대시보드 꺼짐" }
        }
        "monitor_on" {
            Start-Process -FilePath (Join-Path $sdir "run_monitor_windows.bat") -WorkingDirectory $sdir
            return "모니터 창을 띄움 (수집·업로드 먼저 → 모니터). 창 안은 클릭하지 말 것"
        }
        "status" {
            $t = "== 시각 ==`n" + (Get-Date -Format "yyyy-MM-dd HH:mm:ss") + "`n"
            $t += "`n== SOXL_cloud git (최근 8) ==`n" + ((git -C $repo log -8 --format="%ad %h %s" --date=format:"%m-%d %H:%M" 2>&1) -join "`n")
            $t += "`n`n== git status ==`n" + ((git -C $repo status -sb 2>&1 | Select-Object -First 20) -join "`n")
            $t += "`n`n== 원격 claude 브랜치 (최근 5) ==`n" + ((git -C $repo for-each-ref --sort=-committerdate --count=5 --format="%(committerdate:format:%m-%d %H:%M) %(refname:short)" refs/remotes/origin/claude 2>&1) -join "`n")
            $t += "`n`n== 파이썬 프로세스 ==`n" + ((Get-CimInstance Win32_Process -Filter "Name like 'python%'" | ForEach-Object { "$($_.ProcessId)  $($_.CommandLine)" }) -join "`n")
            $t += "`n`n== 대시보드 포트 8765 ==`n" + $(if (Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue) { "켜짐" } else { "꺼짐" })
            $lg = Join-Path $sdir "daily_collect.log"
            if (Test-Path $lg) { $t += "`n`n== daily_collect.log 마지막 15줄 ==`n" + ((Get-Content -LiteralPath $lg -Tail 15 -Encoding UTF8) -join "`n") }
            return $t
        }
        "fetch" {
            return "git fetch: " + ((git -C $repo fetch origin --prune 2>&1) -join "`n") + "`n" + ((git -C $repo for-each-ref --sort=-committerdate --count=5 --format="%(committerdate:format:%m-%d %H:%M) %(refname:short)" refs/remotes/origin 2>&1) -join "`n")
        }
        default { return $null }
    }
}

RL "runner 시작 (PID $PID)"
while ($true) {
    Set-Content -LiteralPath (Join-Path $base "heartbeat.txt") -Value (Get-Date -Format "yyyy-MM-dd HH:mm:ss") -Encoding UTF8
    foreach ($f in (Get-ChildItem -LiteralPath $inbox -Filter "*.req" -File -ErrorAction SilentlyContinue | Sort-Object LastWriteTime)) {
        $id = $f.BaseName
        if ($id -notmatch '^[A-Za-z0-9_-]{1,64}$') { RL "이름 형식 거부: $($f.Name)"; Move-Item -LiteralPath $f.FullName -Destination (Join-Path $done ($f.Name + ".bad")) -Force; continue }
        $name = ((Get-Content -LiteralPath $f.FullName -Raw -Encoding UTF8) -replace '[\s﻿]', '').ToLower()
        Move-Item -LiteralPath $f.FullName -Destination (Join-Path $done $f.Name) -Force
        $out = Join-Path $outbox "$id.txt"
        Set-Content -LiteralPath $out -Value "실행 중: $name  (시작 $(Get-Date -Format 'HH:mm:ss'))" -Encoding UTF8
        RL "요청 $id : $name"
        try { $r = Do-Cmd $name } catch { $r = "실행 중 예외: $_" }
        if ($null -eq $r) { $r = "거부: '$name' 은(는) 허용 목록에 없음 (ping push collect dash_on dash_off monitor_on status fetch)"; RL "거부 $id : $name" }
        Set-Content -LiteralPath $out -Value ("명령: $name`n끝난 시각: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')`n`n" + $r) -Encoding UTF8
        RL "완료 $id"
    }
    Start-Sleep -Seconds 5
}
