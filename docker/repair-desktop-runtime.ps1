[CmdletBinding()]
param([switch]$NoStart)

$ErrorActionPreference = 'Stop'
$localAppData = [Environment]::GetFolderPath('LocalApplicationData')
$dockerInstall = [IO.Path]::GetFullPath('C:\Program Files\Docker')
$desktop = Join-Path $dockerInstall 'Docker\Docker Desktop.exe'
$stamp = Get-Date -Format 'yyyyMMddHHmmss'

if (-not (Test-Path -LiteralPath $desktop)) {
    throw "Docker Desktop was not found at $desktop"
}

# Limit termination to executables installed below C:\Program Files\Docker.
$processes = Get-CimInstance Win32_Process | Where-Object {
    $_.ExecutablePath -and
    [IO.Path]::GetFullPath($_.ExecutablePath).StartsWith(
        $dockerInstall + [IO.Path]::DirectorySeparatorChar,
        [StringComparison]::OrdinalIgnoreCase
    )
}
foreach ($process in $processes) {
    Stop-Process -Id $process.ProcessId -Force -ErrorAction SilentlyContinue
}

$runtimeSpecs = @(
    @{ Path = Join-Path $localAppData 'Docker\run'; Socket = 'dockerInference' },
    @{ Path = Join-Path $localAppData 'docker-secrets-engine'; Socket = 'engine.sock' }
)
$backups = @()

foreach ($spec in $runtimeSpecs) {
    $path = [IO.Path]::GetFullPath($spec.Path)
    if (-not $path.StartsWith($localAppData + [IO.Path]::DirectorySeparatorChar)) {
        throw "Refusing to touch a path outside LocalAppData: $path"
    }
    if (-not (Test-Path -LiteralPath $path)) {
        New-Item -ItemType Directory -Path $path | Out-Null
        continue
    }

    $directory = Get-Item -LiteralPath $path -Force
    if ($directory.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw "Refusing to move a runtime parent that is itself a reparse point: $path"
    }
    $hasStaleSocket = Get-ChildItem -LiteralPath $path -Force | Where-Object Name -EQ $spec.Socket
    if (-not $hasStaleSocket) {
        continue
    }

    $backup = "$path-stale-$stamp"
    if (Test-Path -LiteralPath $backup) {
        throw "Backup path already exists: $backup"
    }
    Move-Item -LiteralPath $path -Destination $backup
    New-Item -ItemType Directory -Path $path | Out-Null
    $backups += $backup
}

if (-not $NoStart) {
    Start-Process -FilePath $desktop -WindowStyle Hidden
}

if ($backups.Count) {
    Write-Output "Backed up stale Docker runtime directories:"
    $backups | ForEach-Object { Write-Output "  $_" }
} else {
    Write-Output 'No matching stale Docker runtime sockets were found.'
}
if (-not $NoStart) {
    Write-Output 'Docker Desktop start requested.'
}

