param(
    [string]$ConfigPath = ".\config\UELocKit.config.psd1",
    [switch]$CheckToolPaths
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $ConfigPath)) {
    throw "Config file not found: $ConfigPath"
}

$config = Import-PowerShellDataFile -LiteralPath $ConfigPath
$required = @(
    "GameName",
    "LocalizationTargetName",
    "CultureFolder",
    "CultureCode",
    "PackageName",
    "PackageMode"
)
$errors = New-Object System.Collections.Generic.List[string]

foreach ($name in $required) {
    if (-not $config.ContainsKey($name) -or [string]::IsNullOrWhiteSpace([string]$config[$name])) {
        $errors.Add("Missing required config value: $name")
    }
}

if ($config.ContainsKey("PackageMode") -and [string]$config.PackageMode -notin @("Loose", "Pak", "IOStore")) {
    $errors.Add("PackageMode must be Loose, Pak, or IOStore")
}

foreach ($name in @("GameName", "LocalizationTargetName", "CultureFolder")) {
    if ($config.ContainsKey($name) -and [string]$config[$name] -match '[\\/]') {
        $errors.Add("$name must be a single folder/name segment")
    }
}

if ($config.ContainsKey("PackageName") -and [string]$config.PackageName -match '[\\/:*?"<>|]') {
    $errors.Add("PackageName contains characters that are unsafe in a filename")
}

if ($config.ContainsKey("CultureCode") -and [string]$config.CultureCode -notmatch '^[A-Za-z]{2,3}(?:-[A-Za-z0-9]+)*$') {
    $errors.Add("CultureCode does not look like an Unreal culture code")
}

if ($CheckToolPaths) {
    $toolChecks = @{
        UnrealLocresPath = "UNREALLOCRES_EXE"
        UnrealPakPath = "UNREALPAK_EXE"
    }
    if ($config.PackageMode -eq "IOStore") {
        $toolChecks["RetocPath"] = "RETOC_EXE"
    }
    foreach ($entry in $toolChecks.GetEnumerator()) {
        $configured = if ($config.ContainsKey($entry.Key)) { [string]$config[$entry.Key] } else { "" }
        $candidate = if ($configured) { $configured } else { [Environment]::GetEnvironmentVariable($entry.Value) }
        if ([string]::IsNullOrWhiteSpace($candidate) -or -not (Test-Path -LiteralPath $candidate)) {
            $errors.Add("Could not find $($entry.Key). Set it in config or $($entry.Value)")
        }
    }
}

if ($errors.Count -gt 0) {
    $errors | ForEach-Object { Write-Error $_ }
    exit 1
}

Write-Host "Config is valid: $ConfigPath"
