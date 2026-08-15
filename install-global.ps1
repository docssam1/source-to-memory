param(
    [switch]$CodexOnly,
    [switch]$ClaudeOnly
)

$ErrorActionPreference = "Stop"
$source = Join-Path $PSScriptRoot "skill\source-to-memory"
if (-not (Test-Path -LiteralPath (Join-Path $source "SKILL.md"))) {
    throw "Skill source not found: $source"
}

$targets = @()
if ($CodexOnly) {
    $targets += Join-Path $HOME ".codex\skills\source-to-memory"
} elseif ($ClaudeOnly) {
    $targets += Join-Path $HOME ".claude\skills\source-to-memory"
} else {
    $targets += Join-Path $HOME ".codex\skills\source-to-memory"
    $targets += Join-Path $HOME ".claude\skills\source-to-memory"
    $targets += Join-Path $HOME ".agents\skills\source-to-memory"
}

foreach ($target in $targets) {
    New-Item -ItemType Directory -Path $target -Force | Out-Null
    Copy-Item -Path (Join-Path $source "*") -Destination $target -Recurse -Force
    if (-not (Test-Path -LiteralPath (Join-Path $target "SKILL.md"))) {
        throw "Installation verification failed: $target"
    }
    Write-Output "Installed: $target"
}
