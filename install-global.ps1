[CmdletBinding()]
param(
    [ValidateSet("all", "source-to-memory", "evidence-gated-learning-pipeline")]
    [string]$Skill = "all",

    [ValidateSet("Common", "Claude", "CodexHome")]
    [string[]]$Target = @("Common"),

    [switch]$DryRun
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = "Stop"

$knownSkills = @("source-to-memory", "evidence-gated-learning-pipeline")
$pathComparison = if ($env:OS -eq "Windows_NT") {
    [StringComparison]::OrdinalIgnoreCase
} else {
    [StringComparison]::Ordinal
}

function Get-NormalizedPath {
    param([Parameter(Mandatory = $true)][string]$Path)

    return [IO.Path]::GetFullPath($Path).TrimEnd(
        [IO.Path]::DirectorySeparatorChar,
        [IO.Path]::AltDirectorySeparatorChar
    )
}

function Get-ExistingItem {
    param([Parameter(Mandatory = $true)][string]$Path)

    return Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
}

function Assert-NoReparseComponents {
    param([Parameter(Mandatory = $true)][string]$Path)

    $current = [IO.Path]::GetFullPath($Path)
    while ($true) {
        $item = Get-ExistingItem -Path $current
        if ($null -ne $item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Refusing reparse-point or symlink destination component: $current"
        }

        $parent = [IO.Directory]::GetParent($current)
        if ($null -eq $parent -or $parent.FullName -eq $current) {
            break
        }
        $current = $parent.FullName
    }
}

function Assert-NoReparseTree {
    param([Parameter(Mandatory = $true)][string]$Path)

    Assert-NoReparseComponents -Path $Path
    $item = Get-ExistingItem -Path $Path
    if ($null -eq $item) {
        return
    }
    if (-not $item.PSIsContainer) {
        throw "Destination exists and is not a directory: $Path"
    }

    $reparseItem = Get-ChildItem -LiteralPath $Path -Force -Recurse -ErrorAction Stop |
        Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint } |
        Select-Object -First 1
    if ($null -ne $reparseItem) {
        throw "Refusing destination tree containing a reparse point or symlink: $($reparseItem.FullName)"
    }
}

function Get-FrontmatterValue {
    param(
        [Parameter(Mandatory = $true)][AllowEmptyString()][string[]]$Lines,
        [Parameter(Mandatory = $true)][string]$Key
    )

    if ($Lines.Count -lt 3 -or $Lines[0].Trim() -ne "---") {
        throw "SKILL.md must begin with YAML frontmatter"
    }

    $value = $null
    $closed = $false
    for ($index = 1; $index -lt $Lines.Count; $index++) {
        $line = $Lines[$index].Trim()
        if ($line -eq "---") {
            $closed = $true
            break
        }
        if ($line -match ("^" + [regex]::Escape($Key) + "\s*:\s*(.+)$")) {
            if ($null -ne $value) {
                throw "SKILL.md frontmatter contains duplicate '$Key' entries"
            }
            $value = $Matches[1].Trim().Trim('"').Trim("'")
        }
    }
    if (-not $closed) {
        throw "SKILL.md frontmatter is missing its closing delimiter"
    }
    if ($null -eq $value) {
        return ""
    }
    return $value
}

function Assert-ValidSkill {
    param(
        [Parameter(Mandatory = $true)][string]$Source,
        [Parameter(Mandatory = $true)][string]$ExpectedName
    )

    $sourceItem = Get-ExistingItem -Path $Source
    if ($null -eq $sourceItem -or -not $sourceItem.PSIsContainer) {
        throw "Skill source directory not found: $Source"
    }
    Assert-NoReparseTree -Path $Source

    $skillFile = Join-Path $Source "SKILL.md"
    if (-not (Test-Path -LiteralPath $skillFile -PathType Leaf)) {
        throw "Skill source is missing SKILL.md: $Source"
    }

    $lines = @(Get-Content -LiteralPath $skillFile -Encoding UTF8)
    $name = Get-FrontmatterValue -Lines $lines -Key "name"
    $description = Get-FrontmatterValue -Lines $lines -Key "description"
    if ($name -ne $ExpectedName) {
        throw "SKILL.md name '$name' does not match directory '$ExpectedName': $skillFile"
    }
    if ($name -notmatch '^[a-z0-9]+(?:-[a-z0-9]+)*$') {
        throw "Invalid skill name in SKILL.md: $name"
    }
    if ([string]::IsNullOrWhiteSpace($description)) {
        throw "SKILL.md description is required: $skillFile"
    }
    if (($lines -join "`n") -match '(?i)\[TODO|TODO\s*:') {
        throw "SKILL.md contains an unfinished TODO placeholder: $skillFile"
    }
}

function Test-ExcludedSkillPath {
    param([Parameter(Mandatory = $true)][string]$RelativePath)

    $segments = @($RelativePath -split '[\\/]')
    foreach ($segment in $segments) {
        if ($segment -in @("__pycache__", ".pytest_cache", ".source-memory", ".evidence-pipeline", ".git")) {
            return $true
        }
    }

    $name = $segments[-1]
    if ($name -in @(".DS_Store", "Thumbs.db", "source-memory.json", "pipeline.json", ".env")) {
        return $true
    }
    if ($name -match '(?i)\.(pyc|pyo|tmp|log)$' -or $name -match '^\.env\.' -or $name -match '\.local$') {
        return $true
    }
    return $false
}

function Copy-SkillToStage {
    param(
        [Parameter(Mandatory = $true)][string]$Source,
        [Parameter(Mandatory = $true)][string]$Stage
    )

    New-Item -ItemType Directory -Path $Stage -ErrorAction Stop | Out-Null
    $sourcePrefix = $Source.TrimEnd('\', '/') + [IO.Path]::DirectorySeparatorChar
    foreach ($file in Get-ChildItem -LiteralPath $Source -File -Force -Recurse -ErrorAction Stop) {
        $relativePath = $file.FullName.Substring($sourcePrefix.Length)
        if (Test-ExcludedSkillPath -RelativePath $relativePath) {
            continue
        }

        $stagedFile = Join-Path $Stage $relativePath
        $stagedParent = Split-Path -Parent $stagedFile
        if (-not (Test-Path -LiteralPath $stagedParent -PathType Container)) {
            New-Item -ItemType Directory -Path $stagedParent -Force -ErrorAction Stop | Out-Null
        }
        Copy-Item -LiteralPath $file.FullName -Destination $stagedFile -Force -ErrorAction Stop
    }
}

function Assert-ChildPath {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][string]$Parent
    )

    $fullPath = Get-NormalizedPath -Path $Path
    $fullParent = Get-NormalizedPath -Path $Parent
    $prefix = $fullParent + [IO.Path]::DirectorySeparatorChar
    if (-not $fullPath.StartsWith($prefix, $pathComparison)) {
        throw "Refusing path outside installer target root: $fullPath"
    }
}

function Remove-InstallerTree {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][string]$TargetRoot,
        [Parameter(Mandatory = $true)][string]$SkillName
    )

    $item = Get-ExistingItem -Path $Path
    if ($null -eq $item) {
        return
    }

    Assert-ChildPath -Path $Path -Parent $TargetRoot
    Assert-NoReparseTree -Path $Path
    $leaf = Split-Path -Leaf $Path
    $allowed = (
        $leaf -eq $SkillName -or
        $leaf.StartsWith(".$SkillName.stage-", [StringComparison]::Ordinal) -or
        $leaf.StartsWith(".$SkillName.backup-", [StringComparison]::Ordinal)
    )
    if (-not $allowed) {
        throw "Refusing to remove unrecognized installer path: $Path"
    }
    Remove-Item -LiteralPath $Path -Recurse -Force -ErrorAction Stop
}

function Install-OneSkill {
    param(
        [Parameter(Mandatory = $true)][string]$SkillName,
        [Parameter(Mandatory = $true)][string]$Source,
        [Parameter(Mandatory = $true)][string]$TargetRoot
    )

    Assert-NoReparseComponents -Path $TargetRoot
    if (-not (Test-Path -LiteralPath $TargetRoot -PathType Container)) {
        New-Item -ItemType Directory -Path $TargetRoot -Force -ErrorAction Stop | Out-Null
    }
    Assert-NoReparseComponents -Path $TargetRoot

    $destination = Join-Path $TargetRoot $SkillName
    Assert-NoReparseTree -Path $destination
    $token = [Guid]::NewGuid().ToString("N")
    $stage = Join-Path $TargetRoot ".$SkillName.stage-$token"
    $backup = Join-Path $TargetRoot ".$SkillName.backup-$token"
    $existingMoved = $false
    $installedMoved = $false
    $completed = $false

    try {
        Copy-SkillToStage -Source $Source -Stage $stage
        Assert-ValidSkill -Source $stage -ExpectedName $SkillName

        if ($null -ne (Get-ExistingItem -Path $destination)) {
            Move-Item -LiteralPath $destination -Destination $backup -ErrorAction Stop
            $existingMoved = $true
        }

        Move-Item -LiteralPath $stage -Destination $destination -ErrorAction Stop
        $installedMoved = $true
        Assert-ValidSkill -Source $destination -ExpectedName $SkillName
        if (-not (Test-Path -LiteralPath (Join-Path $destination "SKILL.md") -PathType Leaf)) {
            throw "Installation verification failed: $destination"
        }

        $completed = $true
        Write-Output "Installed $SkillName -> $destination"
    } catch {
        $originalError = $_
        if ($installedMoved -and $null -ne (Get-ExistingItem -Path $destination)) {
            Remove-InstallerTree -Path $destination -TargetRoot $TargetRoot -SkillName $SkillName
        }
        if ($existingMoved -and $null -ne (Get-ExistingItem -Path $backup) -and $null -eq (Get-ExistingItem -Path $destination)) {
            Move-Item -LiteralPath $backup -Destination $destination -ErrorAction Stop
        }
        throw $originalError
    } finally {
        if ($null -ne (Get-ExistingItem -Path $stage)) {
            Remove-InstallerTree -Path $stage -TargetRoot $TargetRoot -SkillName $SkillName
        }
        if ($completed -and $null -ne (Get-ExistingItem -Path $backup)) {
            try {
                Remove-InstallerTree -Path $backup -TargetRoot $TargetRoot -SkillName $SkillName
            } catch {
                Write-Warning "Installed successfully, but backup cleanup failed: $backup"
            }
        }
    }
}

if ([string]::IsNullOrWhiteSpace($HOME)) {
    throw "HOME is not set"
}

$selectedSkills = if ($Skill -eq "all") { $knownSkills } else { @($Skill) }
$selectedTargets = @($Target | Select-Object -Unique)
if ($selectedTargets -contains "Common" -and $selectedTargets -contains "CodexHome") {
    throw "Common and CodexHome are alternative Codex discovery roots. Select only one to avoid duplicate skill copies."
}

$targetRoots = @()
foreach ($targetName in $selectedTargets) {
    switch ($targetName) {
        "Common" {
            $root = Join-Path $HOME ".agents\skills"
        }
        "Claude" {
            $root = Join-Path $HOME ".claude\skills"
        }
        "CodexHome" {
            if ([string]::IsNullOrWhiteSpace($env:CODEX_HOME)) {
                throw "CODEX_HOME must be set when Target includes CodexHome"
            }
            if (-not [IO.Path]::IsPathRooted($env:CODEX_HOME)) {
                throw "CODEX_HOME must be an absolute path: $($env:CODEX_HOME)"
            }
            $root = Join-Path $env:CODEX_HOME "skills"
        }
    }
    $targetRoots += [PSCustomObject]@{
        Name = $targetName
        Root = Get-NormalizedPath -Path $root
    }
}

$comparer = if ($env:OS -eq "Windows_NT") { [StringComparer]::OrdinalIgnoreCase } else { [StringComparer]::Ordinal }
$seenRoots = New-Object 'System.Collections.Generic.HashSet[string]' $comparer
$uniqueTargetRoots = @()
foreach ($targetRoot in $targetRoots) {
    if ($seenRoots.Add($targetRoot.Root)) {
        $uniqueTargetRoots += $targetRoot
    }
}

$sources = @{}
foreach ($skillName in $selectedSkills) {
    $source = Get-NormalizedPath -Path (Join-Path $PSScriptRoot "skill\$skillName")
    Assert-ValidSkill -Source $source -ExpectedName $skillName
    $sources[$skillName] = $source
}

foreach ($targetRoot in $uniqueTargetRoots) {
    Assert-NoReparseComponents -Path $targetRoot.Root
    foreach ($skillName in $selectedSkills) {
        $destination = Join-Path $targetRoot.Root $skillName
        Assert-NoReparseTree -Path $destination
        if ($DryRun) {
            Write-Output "DRY RUN: install $skillName -> $destination"
        }
    }
}

if ($DryRun) {
    return
}

foreach ($targetRoot in $uniqueTargetRoots) {
    foreach ($skillName in $selectedSkills) {
        Install-OneSkill -SkillName $skillName -Source $sources[$skillName] -TargetRoot $targetRoot.Root
    }
}
