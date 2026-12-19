[CmdletBinding()]
param(
    [Parameter(Position = 0)]
    [string]$PayloadJson = "",

    [switch]$Test,
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

function Decode-Utf8Base64 {
    param([Parameter(Mandatory = $true)][string]$Value)

    return [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($Value))
}

function Get-ObjectProperty {
    param(
        [AllowNull()][object]$InputObject,
        [Parameter(Mandatory = $true)][string]$Name
    )

    if ($null -eq $InputObject) {
        return $null
    }

    $property = $InputObject.PSObject.Properties[$Name]
    if ($null -eq $property) {
        return $null
    }

    return $property.Value
}

function Normalize-Summary {
    param([AllowNull()][object]$Value)

    if ($null -eq $Value) {
        return ""
    }

    $text = [string]$Value
    if ([string]::IsNullOrWhiteSpace($text)) {
        return ""
    }

    $text = ($text -replace '\s+', ' ').Trim()
    $text = $text -replace '\*\*|__', ''
    $text = $text.Trim()

    if ($text.Length -gt 240) {
        $text = $text.Substring(0, 237).TrimEnd() + "..."
    }

    return $text
}

function Get-ProjectName {
    param([AllowNull()][object]$Cwd)

    if ($null -eq $Cwd) {
        return ""
    }

    $path = ([string]$Cwd).TrimEnd([char[]]@('\', '/'))
    if ([string]::IsNullOrWhiteSpace($path)) {
        return ""
    }

    try {
        return Split-Path -Leaf $path
    } catch {
        return ""
    }
}

function Get-ToastAppId {
    $shortcutRoots = @(
        [Environment]::GetFolderPath("ApplicationData"),
        [Environment]::GetFolderPath("CommonApplicationData")
    )

    foreach ($root in $shortcutRoots) {
        if ([string]::IsNullOrWhiteSpace($root)) {
            continue
        }

        $programs = Join-Path $root "Microsoft\Windows\Start Menu\Programs"
        if (
            (Test-Path -LiteralPath (Join-Path $programs "Visual Studio Code\Visual Studio Code.lnk")) -or
            (Test-Path -LiteralPath (Join-Path $programs "Visual Studio Code.lnk"))
        ) {
            return "Microsoft.VisualStudioCode"
        }
    }

    return "{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"
}

function Show-WindowsToast {
    param(
        [Parameter(Mandatory = $true)][string]$Title,
        [Parameter(Mandatory = $true)][string]$Body
    )

    [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null
    [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] > $null

    $xml = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent(
        [Windows.UI.Notifications.ToastTemplateType]::ToastText02
    )
    $textNodes = $xml.GetElementsByTagName("text")
    $textNodes.Item(0).AppendChild($xml.CreateTextNode($Title)) > $null
    $textNodes.Item(1).AppendChild($xml.CreateTextNode($Body)) > $null

    $toast = [Windows.UI.Notifications.ToastNotification]::new($xml)
    $toast.ExpirationTime = [DateTimeOffset]::Now.AddMinutes(10)

    $appId = Get-ToastAppId
    [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($appId).Show($toast)
}

function Show-FallbackBalloon {
    param(
        [Parameter(Mandatory = $true)][string]$Title,
        [Parameter(Mandatory = $true)][string]$Body
    )

    Add-Type -AssemblyName System.Windows.Forms
    Add-Type -AssemblyName System.Drawing

    $icon = New-Object System.Windows.Forms.NotifyIcon
    try {
        $icon.Icon = [System.Drawing.SystemIcons]::Information
        $icon.Text = "Codex"
        $icon.BalloonTipTitle = $Title
        $icon.BalloonTipText = $Body
        $icon.Visible = $true
        $icon.ShowBalloonTip(10000)
        Start-Sleep -Milliseconds 1200
    } finally {
        $icon.Dispose()
    }
}

function Write-NotifierError {
    param([Parameter(Mandatory = $true)][string]$Message)

    try {
        $logPath = Join-Path ([IO.Path]::GetTempPath()) "codex-task-notifier.log"
        $timestamp = [DateTimeOffset]::UtcNow.
            ToOffset([TimeSpan]::FromHours(8)).
            ToString("o")
        Add-Content -LiteralPath $logPath -Value ("[$timestamp] $Message") -Encoding UTF8
    } catch {
        # Notification failures must never interfere with the completed task.
    }
}

$defaultTitle = Decode-Utf8Base64 "Q29kZXgg5Lu75Yqh5a6M5oiQ"
$defaultBody = Decode-Utf8Base64 "5pys6L2u5Lu75Yqh5bey5aSE55CG5a6M5oiQ44CC"

if ($Test) {
    $payload = [pscustomobject]@{
        type = "agent-turn-complete"
        cwd = (Get-Location).Path
        "last-assistant-message" = $defaultBody
    }
} elseif ([string]::IsNullOrWhiteSpace($PayloadJson)) {
    exit 0
} else {
    try {
        $payload = $PayloadJson | ConvertFrom-Json
    } catch {
        Write-NotifierError ("Invalid payload JSON: " + $_.Exception.Message)
        exit 1
    }
}

$eventType = Get-ObjectProperty $payload "type"
if ($eventType -and $eventType -ne "agent-turn-complete") {
    exit 0
}

$summary = Normalize-Summary (Get-ObjectProperty $payload "last-assistant-message")
if ([string]::IsNullOrWhiteSpace($summary)) {
    $summary = $defaultBody
}

$project = Get-ProjectName (Get-ObjectProperty $payload "cwd")
$title = $defaultTitle
if (-not [string]::IsNullOrWhiteSpace($project)) {
    $title = "$defaultTitle - $project"
}

$appId = Get-ToastAppId
if ($DryRun) {
    [pscustomobject]@{
        title = $title
        body = $summary
        appId = $appId
    } | ConvertTo-Json -Compress
    exit 0
}

try {
    Show-WindowsToast -Title $title -Body $summary
} catch {
    $toastError = $_.Exception.Message
    try {
        Show-FallbackBalloon -Title $title -Body $summary
    } catch {
        Write-NotifierError (
            "Toast failed: {0}; fallback failed: {1}" -f $toastError, $_.Exception.Message
        )
        exit 1
    }
}
