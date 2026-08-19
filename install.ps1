# Claude Speech Police — installer (Windows, PowerShell 5.1+)
#
#   .\install.ps1              install, then verify
#   .\install.ps1 -VerifyOnly  check an existing install, change nothing
#   .\install.ps1 -Uninstall   remove the hooks and the settings entries
#
# Copies four hooks and two rule files into your Claude config directory and
# registers three hook events in settings.json. Existing settings are merged,
# never replaced: anything already registered stays registered.
#
# Every landed file is verified by hash afterwards. A copy call returning
# success is not evidence the bytes arrived.

param(
    [switch]$VerifyOnly,
    [switch]$Uninstall
)

$ErrorActionPreference = 'Stop'
$Repo = $PSScriptRoot
$Home_ = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR }
         else { Join-Path $env:USERPROFILE '.claude' }
$Settings = Join-Path $Home_ 'settings.json'

$Hooks = @('speech_police.py', 'session_guard.py', 'tool_directive.py', 'are_you_sure.py')
$Rules = @('markers.md', 'speech-profile.md')

# event -> (matcher, script). A null matcher means the event has no matcher.
$Registrations = @(
    @{ Event = 'Stop';             Matcher = $null;             Script = 'speech_police.py' },
    @{ Event = 'SessionStart';     Matcher = $null;             Script = 'session_guard.py' },
    @{ Event = 'UserPromptSubmit'; Matcher = $null;             Script = 'tool_directive.py' }
    # are_you_sure.py is optional and off by default. To enable it, uncomment:
    # ,@{ Event = 'PreToolUse';    Matcher = 'Bash|PowerShell'; Script = 'are_you_sure.py' }
)

function Read-Json($path) {
    if (Test-Path $path) {
        $raw = Get-Content $path -Raw
        if ($raw.Trim()) { return $raw | ConvertFrom-Json -AsHashtable }
    }
    return @{}
}

function Write-Json($path, $data) {
    New-Item -ItemType Directory -Force (Split-Path $path) | Out-Null
    ($data | ConvertTo-Json -Depth 20) | Set-Content $path -Encoding UTF8
}

function Hook-Command($script) {
    $p = (Join-Path (Join-Path $Home_ 'hooks') $script) -replace '\\', '/'
    return "python `"$p`""
}

function Install-Files {
    New-Item -ItemType Directory -Force (Join-Path $Home_ 'hooks') | Out-Null
    New-Item -ItemType Directory -Force (Join-Path $Home_ 'rules') | Out-Null
    foreach ($h in $Hooks) {
        Copy-Item (Join-Path $Repo "hooks\$h") (Join-Path $Home_ "hooks\$h") -Force
    }
    foreach ($r in $Rules) {
        Copy-Item (Join-Path $Repo "rules\$r") (Join-Path $Home_ "rules\$r") -Force
    }
}

function Register-Hooks {
    $j = Read-Json $Settings
    if (-not $j.ContainsKey('hooks')) { $j['hooks'] = @{} }
    foreach ($reg in $Registrations) {
        $ev = $reg.Event
        if (-not $j['hooks'].ContainsKey($ev)) { $j['hooks'][$ev] = @() }
        $cmd = Hook-Command $reg.Script
        $already = $false
        foreach ($group in $j['hooks'][$ev]) {
            foreach ($h in $group['hooks']) {
                if ($h['command'] -like "*$($reg.Script)*") { $already = $true }
            }
        }
        if ($already) { continue }
        $group = @{ hooks = @(@{ type = 'command'; command = $cmd; timeout = 10 }) }
        if ($reg.Matcher) { $group['matcher'] = $reg.Matcher }
        $j['hooks'][$ev] = @($j['hooks'][$ev]) + $group
    }
    Write-Json $Settings $j
}

function Unregister-Hooks {
    $j = Read-Json $Settings
    if (-not $j.ContainsKey('hooks')) { return }
    foreach ($ev in @($j['hooks'].Keys)) {
        $kept = @()
        foreach ($group in $j['hooks'][$ev]) {
            $ours = $false
            foreach ($h in $group['hooks']) {
                foreach ($name in $Hooks) {
                    if ($h['command'] -like "*$name*") { $ours = $true }
                }
            }
            if (-not $ours) { $kept += $group }
        }
        $j['hooks'][$ev] = $kept
    }
    Write-Json $Settings $j
}

function Verify {
    $fail = 0
    foreach ($h in $Hooks) {
        $src = Join-Path $Repo "hooks\$h"
        $dst = Join-Path $Home_ "hooks\$h"
        if (-not (Test-Path $dst)) { "MISSING   $dst"; $fail++; continue }
        $a = (Get-FileHash $src).Hash
        $b = (Get-FileHash $dst).Hash
        if ($a -ne $b) { "MISMATCH  $dst"; $fail++ }
        else { "ok  {0}  {1}" -f $a.Substring(0, 8), $h }
    }
    foreach ($r in $Rules) {
        $src = Join-Path $Repo "rules\$r"
        $dst = Join-Path $Home_ "rules\$r"
        if (-not (Test-Path $dst)) { "MISSING   $dst"; $fail++; continue }
        $a = (Get-FileHash $src).Hash
        $b = (Get-FileHash $dst).Hash
        if ($a -ne $b) { "MISMATCH  $dst"; $fail++ }
        else { "ok  {0}  {1}" -f $a.Substring(0, 8), $r }
    }
    # The gate is the point of the install, so prove it can read its census.
    $probe = 'import importlib.util,sys;' +
             "s=importlib.util.spec_from_file_location('sp', r'$Home_\hooks\speech_police.py');" +
             'm=importlib.util.module_from_spec(s); s.loader.exec_module(m);' +
             'c=m.census(); print("census rows:", len(c)); sys.exit(0 if c else 1)'
    python -c $probe
    if ($LASTEXITCODE -ne 0) { "CENSUS EMPTY — the gate would block every reply"; $fail++ }

    $j = Read-Json $Settings
    foreach ($reg in $Registrations) {
        $found = $false
        if ($j.ContainsKey('hooks') -and $j['hooks'].ContainsKey($reg.Event)) {
            foreach ($group in $j['hooks'][$reg.Event]) {
                foreach ($h in $group['hooks']) {
                    if ($h['command'] -like "*$($reg.Script)*") { $found = $true }
                }
            }
        }
        if ($found) { "ok  registered  {0} -> {1}" -f $reg.Event, $reg.Script }
        else { "NOT REGISTERED  {0} -> {1}" -f $reg.Event, $reg.Script; $fail++ }
    }

    if ($fail -eq 0) { "`nverified: everything landed" }
    else { "`nFAILED: $fail problem(s)"; exit 1 }
}

if ($Uninstall) {
    Unregister-Hooks
    foreach ($h in $Hooks) { Remove-Item (Join-Path $Home_ "hooks\$h") -ErrorAction SilentlyContinue }
    "uninstalled: hooks removed, settings entries dropped, rules left in place"
    exit 0
}

if (-not $VerifyOnly) {
    Install-Files
    Register-Hooks
}
Verify
"`nRestart Claude Code, or open a new session, for the hooks to load."
