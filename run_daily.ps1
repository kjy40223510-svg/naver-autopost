# PC 예약 실행 (2026-12-13~: 네이버 로그인이 필요한 작업은 PC에서만 — 서버와 쿠키를 같이 쓰면 네이버가 세션을 끊음)
#   기본      : ① 오늘~4일 뒤 빈 날을 네이버 예약 발행(19:00)으로 채움(한 번에 최대 2편) ② 오늘 몫이 비었으면 즉시 발행 → 저장소에 기록
#   -Stats    : 통계 수집(stats.py) + 성과 요약(insights.md) → 저장소에 기록 (검색 노출 점검은 서버가 23:50에)
#   -Dry      : 임시저장까지만
param([switch]$Dry, [switch]$Stats)
$ErrorActionPreference = "Continue"
Set-Location -Path $PSScriptRoot
New-Item -ItemType Directory -Force -Path "$PSScriptRoot\logs" | Out-Null
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$log = "$PSScriptRoot\logs\$stamp$(if ($Stats) { '_stats' }).txt"
function Write-Log($m) { "$(Get-Date -Format 'HH:mm:ss') $m" | Out-File -FilePath $log -Append -Encoding utf8 }
function Invoke-Logged([string]$exe, [string[]]$argv) { & $exe @argv *>&1 | Out-File -FilePath $log -Append -Encoding utf8; return $LASTEXITCODE }

# 절전에서 깨어나 실행될 때 작업 중에는 다시 잠들지 않게
Add-Type -Namespace Win32 -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
$ES_CONTINUOUS = [uint32]"0x80000000"; $ES_SYSTEM_REQUIRED = [uint32]"0x00000001"
[void][Win32.Power]::SetThreadExecutionState($ES_CONTINUOUS -bor $ES_SYSTEM_REQUIRED)

$env:PYTHONIOENCODING = "utf-8"
$env:PATH = "$env:USERPROFILE\.local\bin;$env:PATH"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$mutex = New-Object System.Threading.Mutex($false, "Global\NaverBlogAutoPost")
Write-Log "waiting for lock"
if (-not $mutex.WaitOne([TimeSpan]::FromHours(3))) { Write-Log "lock timeout, skip"; exit 1 }
try {
    Invoke-Logged git @("pull", "-q", "--rebase", "--autostash") | Out-Null
    if ($Stats) {
        Write-Log "stats"
        Start-Sleep -Seconds 20   # 직전 작업의 브라우저가 완전히 닫히도록
        $rc = Invoke-Logged python @("stats.py")
        if ($rc -ne 0) { Write-Log "stats retry"; Start-Sleep -Seconds 60; Invoke-Logged python @("stats.py") | Out-Null }
        Invoke-Logged python @("insights.py") | Out-Null
        $msg = "stats (PC): $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
    } else {
        if (-not $Dry) {
            # 1) 앞으로 며칠은 네이버 '예약 발행'으로 채움 → PC가 꺼져 있어도 매일 19:00 발행
            Write-Log "ahead"
            $rc = Invoke-Logged python @("run_ci.py", "--ahead", "4")
            Write-Log "ahead exit $rc"
            Invoke-Logged git @("add", "posts") | Out-Null
            Invoke-Logged git @("commit", "-q", "-m", "schedule (PC): $(Get-Date -Format 'yyyy-MM-dd HH:mm')") | Out-Null
        }
        # 2) 오늘 몫이 비어 있고 19시가 지났으면 바로 발행 (예약·발행돼 있으면 DAILY_LIMIT으로 건너뜀)
        $a = @("run_ci.py"); if ($Dry) { $a += "--dry" }
        Write-Log "post $($a -join ' ')"
        $rc = Invoke-Logged python $a
        Write-Log "run_ci exit $rc"
        $msg = "post (PC): $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
    }
    Invoke-Logged git @("add", "posts", "stats", "notes") | Out-Null
    git diff --cached --quiet
    if ($LASTEXITCODE -ne 0) {
        Invoke-Logged git @("commit", "-q", "-m", $msg) | Out-Null
    }
    # 예약 단계에서 만든 커밋까지 항상 올린다
    Invoke-Logged git @("pull", "-q", "--rebase") | Out-Null
    Invoke-Logged git @("push", "-q") | Out-Null
    Write-Log "done"
}
finally {
    $mutex.ReleaseMutex(); $mutex.Dispose()
    [void][Win32.Power]::SetThreadExecutionState($ES_CONTINUOUS)
}
