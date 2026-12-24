param(
    [string]$PackageName = "MyUnrealGame-LocMod_P",
    [string]$CultureFolder = "bg",
    [string]$CultureCode = "bg-BG",
    [ValidateSet("auto", "csv", "json")]
    [string]$TranslationFormat = "auto",
    [string]$WorkspaceRoot = "",
    [string]$ConfigPath = "",
    [string]$GameName = "MyUnrealGame",
    [string]$LocalizationTargetName = "Game",
    [ValidateSet("Auto", "Loose", "Pak", "IOStore")]
    [string]$PackageMode = "Pak",
    [bool]$IncludeLocmeta = $true,
    [string]$GamePaksDir = "",
    [string]$UnrealPakPath = "",
    [string]$RetocPath = "",
    [bool]$DeployToGame = $false
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($WorkspaceRoot)) {
    $WorkspaceRoot = Split-Path -Parent (Split-Path -Parent $PSCommandPath)
}

if ([string]::IsNullOrWhiteSpace($ConfigPath)) {
    $defaultConfigPath = Join-Path $WorkspaceRoot "config\UELocKit.config.psd1"
    if (Test-Path -LiteralPath $defaultConfigPath) {
        $ConfigPath = $defaultConfigPath
    }
}

$config = $null
if (-not [string]::IsNullOrWhiteSpace($ConfigPath)) {
    if (-not (Test-Path -LiteralPath $ConfigPath)) {
        throw "Config file not found: $ConfigPath"
    }
    $config = Import-PowerShellDataFile -LiteralPath $ConfigPath
}

function Resolve-FirstExistingPath {
    param(
        [string[]]$Candidates
    )

    foreach ($candidate in $Candidates) {
        if ([string]::IsNullOrWhiteSpace($candidate)) {
            continue
        }
        if (Test-Path -LiteralPath $candidate) {
            return $candidate
        }
    }

    return $null
}

function Get-ConfigValue {
    param(
        [hashtable]$Config,
        [string]$Name
    )

    if ($null -ne $Config -and $Config.ContainsKey($Name)) {
        return [string]$Config[$Name]
    }

    return ""
}

if ($PackageName -eq "MyUnrealGame-LocMod_P") {
    $configValue = Get-ConfigValue -Config $config -Name "PackageName"
    if (-not [string]::IsNullOrWhiteSpace($configValue)) {
        $PackageName = $configValue
    }
}
if ($CultureFolder -eq "bg") {
    $configValue = Get-ConfigValue -Config $config -Name "CultureFolder"
    if (-not [string]::IsNullOrWhiteSpace($configValue)) {
        $CultureFolder = $configValue
    }
}
if ($CultureCode -eq "bg-BG") {
    $configValue = Get-ConfigValue -Config $config -Name "CultureCode"
    if (-not [string]::IsNullOrWhiteSpace($configValue)) {
        $CultureCode = $configValue
    }
}
if ($GameName -eq "MyUnrealGame") {
    $configValue = Get-ConfigValue -Config $config -Name "GameName"
    if (-not [string]::IsNullOrWhiteSpace($configValue)) {
        $GameName = $configValue
    }
}
if ($LocalizationTargetName -eq "Game") {
    $configValue = Get-ConfigValue -Config $config -Name "LocalizationTargetName"
    if (-not [string]::IsNullOrWhiteSpace($configValue)) {
        $LocalizationTargetName = $configValue
    }
}
if ($PackageMode -eq "Pak") {
    $configValue = Get-ConfigValue -Config $config -Name "PackageMode"
    if (-not [string]::IsNullOrWhiteSpace($configValue)) {
        $PackageMode = $configValue
    }
}
if ($PackageMode -notin @("Auto", "Loose", "Pak", "IOStore")) {
    throw "Invalid PackageMode '$PackageMode'. Use Auto, Loose, Pak, or IOStore."
}
if ($IncludeLocmeta) {
    $configValue = Get-ConfigValue -Config $config -Name "IncludeLocmeta"
    if ($configValue -eq "False") {
        $IncludeLocmeta = $false
    }
}

$toolsDir = Join-Path $WorkspaceRoot "tools"
$outputDir = Join-Path $WorkspaceRoot "pak-output"
$stagingRoot = Join-Path $WorkspaceRoot "pak-staging\$PackageName"
$stagingGameLocDir = Join-Path $stagingRoot "$GameName\Content\Localization\$LocalizationTargetName"
$stagingCultureDir = Join-Path $stagingGameLocDir $CultureFolder
$responseFile = Join-Path $toolsDir "filelist-$PackageName.txt"
$pakOutput = Join-Path $outputDir "$PackageName.pak"
$utocOutput = Join-Path $outputDir "$PackageName.utoc"
$ucasOutput = Join-Path $outputDir "$PackageName.ucas"
$locmetaOutput = Join-Path $outputDir "$LocalizationTargetName.locmeta"
$locresOutput = Join-Path $WorkspaceRoot ("output\{0}.{1}.locres" -f $LocalizationTargetName, $CultureFolder)
$locresBuildScript = Join-Path $WorkspaceRoot "build-locres.ps1"

if ($PackageMode -ne "Loose" -and [string]::IsNullOrWhiteSpace($UnrealPakPath)) {
    $UnrealPakPath = Resolve-FirstExistingPath @(
        (Get-ConfigValue -Config $config -Name "UnrealPakPath"),
        $env:UNREALPAK_EXE,
        (Join-Path $toolsDir "UnrealPak.exe")
    )
}
if ($PackageMode -eq "IOStore" -and [string]::IsNullOrWhiteSpace($RetocPath)) {
    $RetocPath = Resolve-FirstExistingPath @(
        (Get-ConfigValue -Config $config -Name "RetocPath"),
        $env:RETOC_EXE,
        (Join-Path $toolsDir "retoc\retoc.exe")
    )
}
if ([string]::IsNullOrWhiteSpace($GamePaksDir)) {
    $configValue = Get-ConfigValue -Config $config -Name "GamePaksDir"
    if (-not [string]::IsNullOrWhiteSpace($configValue) -and (Test-Path -LiteralPath $configValue)) {
        $GamePaksDir = $configValue
    }
}
if ($PackageMode -eq "Auto") {
    if ([string]::IsNullOrWhiteSpace($GamePaksDir) -or -not (Test-Path -LiteralPath $GamePaksDir)) {
        throw "PackageMode Auto requires an existing -GamePaksDir."
    }
    $hasUtoc = @(Get-ChildItem -LiteralPath $GamePaksDir -Filter "*.utoc" -File -ErrorAction SilentlyContinue).Count -gt 0
    $hasUcas = @(Get-ChildItem -LiteralPath $GamePaksDir -Filter "*.ucas" -File -ErrorAction SilentlyContinue).Count -gt 0
    $PackageMode = if ($hasUtoc -and $hasUcas) { "IOStore" } else { "Pak" }
    Write-Host "Auto-detected packaging mode: $PackageMode"
}
if ($PackageMode -eq "IOStore" -and [string]::IsNullOrWhiteSpace($RetocPath)) {
    $RetocPath = Resolve-FirstExistingPath @(
        (Get-ConfigValue -Config $config -Name "RetocPath"),
        $env:RETOC_EXE,
        (Join-Path $toolsDir "retoc\retoc.exe")
    )
}

function Write-UeAsciiString {
    param(
        [System.IO.BinaryWriter]$Writer,
        [string]$Value
    )

    $bytes = [System.Text.Encoding]::ASCII.GetBytes($Value + [char]0)
    $Writer.Write([int]$bytes.Length)
    $Writer.Write($bytes)
}

function New-GameLocmeta {
    param(
        [string]$Path,
        [string]$ExtraCulture,
        [string]$LocalizationTarget
    )

    [byte[]]$magic = 0x4f,0xee,0x4c,0xa1,0x68,0x48,0x55,0x83,0x6c,0x4c,0x46,0xbd,0x70,0xda,0x50,0x7c
    $cultures = @(
        "de-DE",
        "en",
        "es-419",
        "fr-FR",
        "it",
        "ja-JP",
        "ko-KR",
        "pt-BR",
        "ru-RU",
        "uk-UA",
        "zh-Hans",
        $ExtraCulture
    )

    $memory = New-Object System.IO.MemoryStream
    $writer = New-Object System.IO.BinaryWriter($memory)
    try {
        $writer.Write($magic)
        $writer.Write([byte]1)
        Write-UeAsciiString -Writer $writer -Value "en"
        Write-UeAsciiString -Writer $writer -Value ("en/{0}.locres" -f $LocalizationTarget)
        $writer.Write([uint32]$cultures.Count)
        foreach ($culture in $cultures) {
            Write-UeAsciiString -Writer $writer -Value $culture
        }
        [System.IO.File]::WriteAllBytes($Path, $memory.ToArray())
    }
    finally {
        $writer.Dispose()
        $memory.Dispose()
    }
}

if (-not (Test-Path -LiteralPath $locresBuildScript)) {
    throw "Missing locres build script: $locresBuildScript"
}
if ($PackageMode -ne "Loose" -and -not $UnrealPakPath) {
    throw "Could not locate UnrealPak.exe. Pass -UnrealPakPath or set UNREALPAK_EXE."
}
if ($PackageMode -ne "Loose" -and -not (Test-Path -LiteralPath $UnrealPakPath)) {
    throw "Missing UnrealPak.exe: $UnrealPakPath"
}
if ($PackageMode -eq "IOStore" -and -not $RetocPath) {
    throw "Could not locate retoc.exe. Pass -RetocPath or set RETOC_EXE."
}
if ($PackageMode -eq "IOStore" -and -not (Test-Path -LiteralPath $RetocPath)) {
    throw "Missing retoc.exe: $RetocPath"
}
if ($DeployToGame -and [string]::IsNullOrWhiteSpace($GamePaksDir)) {
    throw "DeployToGame is enabled, but no game Paks directory was found. Pass -GamePaksDir or set -DeployToGame `$false."
}
if ($DeployToGame -and -not (Test-Path -LiteralPath $GamePaksDir)) {
    throw "Missing game Paks dir: $GamePaksDir"
}

& $locresBuildScript -TranslationFormat $TranslationFormat -WorkspaceRoot $WorkspaceRoot -ConfigPath $ConfigPath -LocalizationTargetName $LocalizationTargetName -CultureTag $CultureFolder

New-Item -ItemType Directory -Force $outputDir | Out-Null
New-Item -ItemType Directory -Force $stagingCultureDir | Out-Null

Copy-Item -LiteralPath $locresOutput -Destination (Join-Path $stagingCultureDir "$LocalizationTargetName.locres") -Force
if ($IncludeLocmeta) {
    New-GameLocmeta -Path $locmetaOutput -ExtraCulture $CultureCode -LocalizationTarget $LocalizationTargetName
    Copy-Item -LiteralPath $locmetaOutput -Destination (Join-Path $stagingGameLocDir "$LocalizationTargetName.locmeta") -Force
}

$responseLines = @()
if ($IncludeLocmeta) {
    $responseLines += ('"' + (Join-Path $stagingGameLocDir "$LocalizationTargetName.locmeta") + '" "../../../' + $GameName + '/Content/Localization/' + $LocalizationTargetName + '/' + $LocalizationTargetName + '.locmeta"')
}
$responseLines += ('"' + (Join-Path $stagingCultureDir "$LocalizationTargetName.locres") + '" "../../../' + $GameName + '/Content/Localization/' + $LocalizationTargetName + '/' + $CultureFolder + '/' + $LocalizationTargetName + '.locres"')
Set-Content -LiteralPath $responseFile -Value $responseLines -Encoding ASCII

if ($PackageMode -eq "Loose") {
    Write-Host "Loose localization files staged: $stagingRoot"
    exit 0
}

foreach ($path in @($pakOutput, $utocOutput, $ucasOutput)) {
    if (Test-Path -LiteralPath $path) {
        Remove-Item -LiteralPath $path -Force
    }
}

& $UnrealPakPath $pakOutput "-create=$responseFile"
if ($LASTEXITCODE -ne 0) {
    throw "UnrealPak failed with exit code $LASTEXITCODE"
}

if ($PackageMode -eq "IOStore") {
    & $RetocPath to-zen --version UE5_6 $pakOutput $utocOutput
    if ($LASTEXITCODE -ne 0) {
        throw "retoc failed with exit code $LASTEXITCODE"
    }
}

if ($DeployToGame) {
    Copy-Item -LiteralPath $pakOutput -Destination (Join-Path $GamePaksDir "$PackageName.pak") -Force
    if ($PackageMode -eq "IOStore") {
        Copy-Item -LiteralPath $utocOutput -Destination (Join-Path $GamePaksDir "$PackageName.utoc") -Force
        Copy-Item -LiteralPath $ucasOutput -Destination (Join-Path $GamePaksDir "$PackageName.ucas") -Force
    }

    Write-Host "Standalone localization release built and deployed:"
    Write-Host " - " (Join-Path $GamePaksDir "$PackageName.pak")
    Write-Host " - " (Join-Path $GamePaksDir "$PackageName.utoc")
    Write-Host " - " (Join-Path $GamePaksDir "$PackageName.ucas")
}
else {
    Write-Host "Standalone localization release built:"
    Write-Host " - " $pakOutput
    if ($PackageMode -eq "IOStore") {
        Write-Host " - " $utocOutput
        Write-Host " - " $ucasOutput
    }
    Write-Host " - " $locmetaOutput
}
