# Register a Windows Scheduled Task for weekday post-market data sync.
# Run install_daily_task.bat, or run this file from PowerShell.
$ErrorActionPreference = "Stop"

$projectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$scriptPath = Join-Path $projectDir "sync_once.py"
$logPath = Join-Path $projectDir "data\sync_task.log"
$taskName = "LHB-Radar-DailySync"

if (-not (Test-Path $scriptPath)) {
    throw "sync_once.py not found: $scriptPath"
}

$pythonwCmd = Get-Command pythonw -ErrorAction SilentlyContinue | Select-Object -First 1
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $pythonwCmd -and -not $pythonCmd) {
    throw "Python 3.10+ was not found in PATH."
}
$exe = if ($pythonwCmd) { $pythonwCmd.Source } else { $pythonCmd.Source }

$quotedScript = '"' + $scriptPath + '"'
$quotedLog = '"' + $logPath + '"'
$arguments = $quotedScript + ' --mode incremental --trigger task --skip-if-current --log-file ' + $quotedLog
$action = New-ScheduledTaskAction -Execute $exe -Argument $arguments -WorkingDirectory $projectDir

# Market data is normally published after 17:00. Later runs retry if needed
# and skip automatically when today's data is already complete.
$times = @("17:50", "20:15", "21:50")
$triggers = @()
foreach ($time in $times) {
    $triggers += New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday, Tuesday, Wednesday, Thursday, Friday -At $time
}

$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 25)

$user = if ($env:USERDOMAIN) { $env:USERDOMAIN + "\" + $env:USERNAME } else { $env:USERNAME }
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $triggers -Settings $settings -User $user -Description "LHB Radar: weekday post-market sync of Dragon-Tiger data and cost snapshots" -Force | Out-Null

Write-Host ""
Write-Host "[OK] Scheduled task registered: $taskName"
Write-Host "     Program : $exe"
Write-Host "     Times   : weekdays 17:50 / 20:15 / 21:50 (skipped when today's data is already complete)"
Write-Host "     Log file: $logPath"
Write-Host ""
Write-Host "The task updates data\lhb_radar.db even when the web window is closed."
Write-Host "Start start.bat next time to read the latest data."
