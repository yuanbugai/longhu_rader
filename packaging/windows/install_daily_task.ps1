# Register a Windows Scheduled Task for the portable LonghuRadar.exe.
# The task runs even when the app window is closed (weekday post-market).
$ErrorActionPreference = "Stop"

$projectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$exe = Join-Path $projectDir "LonghuRadar.exe"
$logPath = Join-Path $projectDir "data\sync_task.log"
$taskName = "LHB-Radar-DailySync"

if (-not (Test-Path $exe)) {
    throw "LonghuRadar.exe not found: $exe"
}

$arguments = '"' + $exe + '" --sync-once --mode incremental --trigger task --skip-if-current --log-file "' + $logPath + '"'
$action = New-ScheduledTaskAction -Execute $exe -Argument $arguments -WorkingDirectory $projectDir
$times = @("17:50", "20:15", "21:50")
$triggers = @()
foreach ($time in $times) {
    $triggers += New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday, Tuesday, Wednesday, Thursday, Friday -At $time
}
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 25)
$user = if ($env:USERDOMAIN) { $env:USERDOMAIN + "\" + $env:USERNAME } else { $env:USERNAME }

Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $triggers -Settings $settings -User $user -Description "LonghuRadar: weekday post-market sync of Dragon-Tiger data and cost snapshots" -Force | Out-Null

Write-Host ""
Write-Host "[OK] Scheduled task registered: $taskName"
Write-Host "     Program : $exe"
Write-Host "     Times   : weekdays 17:50 / 20:15 / 21:50 (skipped when today's data is already complete)"
Write-Host "     Log file: $logPath"
Write-Host ""
Write-Host "The task updates data\lhb_radar.db even when the app window is closed."
