[CmdletBinding()]
param(
    [string]$PayloadJson = "",

    [switch]$Test,
    [switch]$DryRun,

    [Parameter(Position = 0, ValueFromRemainingArguments = $true)]
    [string[]]$NotifyArguments = @()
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

function Get-ThreadLaunchUri {
    param([AllowNull()][object]$Value)

    if ($null -eq $Value) {
        return $null
    }

    $candidate = ([string]$Value).Trim()
    if (
        $candidate -notmatch
        '^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'
    ) {
        return $null
    }

    [Guid]$threadId = [Guid]::Empty
    if (-not [Guid]::TryParse($candidate, [ref]$threadId)) {
        return $null
    }

    $canonicalId = $threadId.ToString("D").ToLowerInvariant()
    return "vscode://openai.chatgpt/local/$canonicalId"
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
        [Parameter(Mandatory = $true)][string]$Body,
        [AllowNull()][string]$LaunchUri = $null,
        [Parameter(Mandatory = $true)][string]$ActionLabel
    )

    [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null
    [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] > $null

    if ([string]::IsNullOrWhiteSpace($LaunchUri)) {
        $xml = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent(
            [Windows.UI.Notifications.ToastTemplateType]::ToastText02
        )
    } else {
        $xml = [Windows.Data.Xml.Dom.XmlDocument]::new()
        $xml.LoadXml(
            '<toast><visual><binding template="ToastGeneric"><text></text><text></text></binding></visual><actions><action content="" activationType="protocol" arguments=""/></actions></toast>'
        ) > $null
        $xml.DocumentElement.SetAttribute("activationType", "protocol")
        $xml.DocumentElement.SetAttribute("launch", $LaunchUri)

        $actionNode = $xml.GetElementsByTagName("action").Item(0)
        $actionNode.SetAttribute("content", $ActionLabel)
        $actionNode.SetAttribute("arguments", $LaunchUri)
    }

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

function Resolve-NotificationPayload {
    param(
        [AllowNull()][string[]]$Arguments,
        [AllowNull()][string]$ExplicitPayload
    )

    $eventType = ""
    $parsedPayload = $null
    $invalidJson = $false
    $PayloadCandidates = @()

    function Add-PayloadCandidate {
        param([string]$Value)

        if (-not ($Value -match '[^\s]')) {
            return
        }

        $text = $Value.Trim()
        $startedWithBrace = $text.StartsWith("{")
        if (-not $startedWithBrace) {
            $text = "{$text}"
        }

        $propertyCount = [regex]::Matches($text, '"([^"]+)"' + "`:").Count
        if ($propertyCount -lt 2) {
            return
        }

        $escapedCandidates = @($text)
        $selectedEscaping = $null
        foreach ($escapingMode in @("Json", "None")) {
            $escapingModeForMatcher = $escapingMode
            $escaped = [regex]::Replace(
                $text,
                '\\(?![\\"/bfnrtu]|u[0-9a-fA-F]{4})',
                {
                    param($match)
                    if ($escapingModeForMatcher -eq "Json") {
                        return "\\"
                    }
                    return ""
                }
            )
            if ($escaped -ne $text) {
                $escapedCandidates += $escaped
            }
        }

        foreach ($escaped in $escapedCandidates) {
            try {
                $candidatePayload = $escaped | ConvertFrom-Json -ErrorAction Stop
            } catch {
                continue
            }

            if ($null -eq $candidatePayload -or $candidatePayload -is [array]) {
                continue
            }

            $sourceEscaping = if ($escaped -eq $text) { "Original" } else { $escapingMode }
            if ($null -eq $selectedEscaping) {
                $selectedEscaping = $sourceEscaping
            }
            $script:PayloadCandidates += [pscustomobject]@{
                Payload = $candidatePayload
                Escaping = $sourceEscaping
                Source = $Value
            }
        }
    }

    if (-not [string]::IsNullOrWhiteSpace($ExplicitPayload)) {
        try {
            Add-PayloadCandidate $ExplicitPayload
        } catch {
            Write-NotifierError ("Explicit payload parse failed: " + $_.Exception.Message)
        }
    }

    foreach ($argument in @($Arguments)) {
        if ($null -eq $argument) {
            continue
        }
        $argumentText = [string]$argument
        if ($argumentText.Trim() -eq "agent-turn-complete") {
            $eventType = $argumentText.Trim()
            continue
        }
        try {
            Add-PayloadCandidate $argumentText
        } catch {
            Write-NotifierError ("Argument payload parse failed: " + $_.Exception.Message)
        }
    }

    $candidateList = @($script:PayloadCandidates)
    if ($candidateList.Count -eq 0) {
        $invalidJson = $true
    } else {
        $parsedCandidate = $candidateList[$candidateList.Count - 1]
        $parsedPayload = $parsedCandidate.Payload
    }

    if ($null -ne $parsedPayload) {
        $payloadEvent = Get-ObjectProperty $parsedPayload "type"
        if (
            -not [string]::IsNullOrWhiteSpace([string]$eventType) -and
            $eventType -ne "agent-turn-complete"
        ) {
            Write-Output "__IGNORE_NOTIFICATION__"
            return $null
        }
        if (
            -not [string]::IsNullOrWhiteSpace([string]$payloadEvent) -and
            $payloadEvent -ne "agent-turn-complete"
        ) {
            Write-Output "__IGNORE_NOTIFICATION__"
            return $null
        }
        return $parsedPayload
    }

    if ($eventType -eq "agent-turn-complete") {
        if ($invalidJson) {
            Write-NotifierError "Invalid notify payload JSON; using the event name only."
        }
        return [pscustomobject]@{ type = $eventType }
    }

    if ($invalidJson) {
        Write-NotifierError "Invalid payload JSON."
        exit 1
    }

    return $null
}

$defaultTitle = Decode-Utf8Base64 "Q29kZXgg5Lu75Yqh5a6M5oiQ"
$defaultBody = Decode-Utf8Base64 "5pys6L2u5Lu75Yqh5bey5aSE55CG5a6M5oiQ44CC"
$openActionLabel = Decode-Utf8Base64 "5omT5byA5Lu75Yqh5Lya6K+d"

if ($Test) {
    $payload = [pscustomobject]@{
        type = "agent-turn-complete"
        cwd = (Get-Location).Path
        "last-assistant-message" = $defaultBody
    }
} else {
    $resolvedPayload = Resolve-NotificationPayload `
        -Arguments $NotifyArguments `
        -ExplicitPayload $PayloadJson
    if ($resolvedPayload -is [array]) {
        $payload = $resolvedPayload[0]
    } else {
        $payload = $resolvedPayload
    }
    if ($null -eq $payload) {
        exit 0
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

$threadId = Get-ObjectProperty $payload "thread-id"
$launchUri = Get-ThreadLaunchUri $threadId

$appId = Get-ToastAppId
if ($DryRun) {
    [pscustomobject]@{
        title = $title
        body = $summary
        appId = $appId
        launchUri = $launchUri
    } | ConvertTo-Json -Compress
    exit 0
}

try {
    Show-WindowsToast `
        -Title $title `
        -Body $summary `
        -LaunchUri $launchUri `
        -ActionLabel $openActionLabel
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
