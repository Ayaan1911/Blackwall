param(
    [ValidateSet('Setup', 'Build', 'Ports', 'Probe', 'Upload', 'Monitor', 'Capture')]
    [string]$Action = 'Build',
    [ValidateSet('serial_smoke', 'i2c_smoke', 'oled_smoke', 'spectre_smoke')]
    [string]$Environment = 'serial_smoke',
    [ValidatePattern('^COM[1-9][0-9]*$')][string]$Port,
    [string]$Python,
    [ValidateRange(1, 3600)][int]$DurationSeconds = 600,
    [switch]$ResetOnOpen
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$env:PLATFORMIO_CORE_DIR = Join-Path $projectRoot '.pio-core'
$env:PLATFORMIO_BUILD_DIR = Join-Path $projectRoot '.pio\build'
$env:PLATFORMIO_LIBDEPS_DIR = Join-Path $projectRoot '.pio\libdeps'
$env:PLATFORMIO_CACHE_DIR = Join-Path $projectRoot '.cache\platformio'
$env:PLATFORMIO_PLATFORMS_DIR = Join-Path $env:PLATFORMIO_CORE_DIR 'platforms'
$env:PLATFORMIO_PACKAGES_DIR = Join-Path $env:PLATFORMIO_CORE_DIR 'packages'
$env:PIP_CACHE_DIR = Join-Path $projectRoot '.cache\pip'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PLATFORMIO_SETTING_ENABLE_TELEMETRY = 'No'
# Core 6.1.19 treats 0 as "check after every command", causing offline delays.
# Defer background upgrade checks for this pinned verification toolchain.
$env:PLATFORMIO_SETTING_CHECK_PLATFORMIO_INTERVAL = '36500'
$env:TEMP = Join-Path $projectRoot '.cache\temp'
$env:TMP = $env:TEMP
New-Item -ItemType Directory -Path $env:TEMP -Force | Out-Null
$venvPython = Join-Path $projectRoot '.tools\venv\Scripts\python.exe'
$pio = Join-Path $projectRoot '.tools\venv\Scripts\platformio.exe'

function Invoke-Checked([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program exited with code $LASTEXITCODE" }
}

if ($Action -eq 'Setup') {
    if (!(Test-Path -LiteralPath $venvPython)) {
        if (!$Python) { $Python = Join-Path $env:USERPROFILE '.platformio\python3\python.exe' }
        if (!(Test-Path -LiteralPath $Python)) { throw 'Pass -Python with a Python 3.11 executable path.' }
        Invoke-Checked $Python @('-c', 'import sys; assert sys.version_info[:2] == (3,11), "Use Python 3.11"')
        Invoke-Checked $Python @('-m', 'venv', (Join-Path $projectRoot '.tools\venv'))
    }
    Invoke-Checked $venvPython @('-m', 'pip', 'install', '--no-cache-dir', 'platformio==6.1.19')
    Invoke-Checked $pio @('--version')
    exit 0
}
if (!(Test-Path -LiteralPath $pio)) { throw 'Run .\tools\blackwall.ps1 Setup first.' }
switch ($Action) {
    'Build' { Invoke-Checked $pio @('run', '--project-dir', $projectRoot, '-e', $Environment) }
    'Ports' { Invoke-Checked $pio @('device', 'list') }
    'Probe' {
        if (!$Port) { throw 'Specify -Port COMx from Ports; do not guess a port.' }
        $esptool = Join-Path $env:PLATFORMIO_PACKAGES_DIR 'tool-esptoolpy\esptool.py'
        if (!(Test-Path -LiteralPath $esptool)) { throw 'Build serial_smoke first to install esptool.' }
        Invoke-Checked $venvPython @($esptool, '--port', $Port, '--baud', '115200', 'chip_id')
        Invoke-Checked $venvPython @($esptool, '--port', $Port, '--baud', '115200', 'flash_id')
    }
    'Upload' {
        if (!$Port) { throw 'Specify -Port COMx after a successful Probe and flash backup.' }
        Invoke-Checked $pio @('run', '--project-dir', $projectRoot, '-e', $Environment, '-t', 'upload', '--upload-port', $Port)
    }
    'Monitor' {
        if (!$Port) { throw 'Specify -Port COMx.' }
        Invoke-Checked $pio @('device', 'monitor', '--port', $Port, '--baud', '115200')
    }
    'Capture' {
        if (!$Port) { throw 'Specify the detected CP210x -Port COMx.' }
        $captureDirectory = Join-Path $projectRoot ('.cache\verification\serial-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
        $captureArgs = @((Join-Path $PSScriptRoot 'serial_capture.py'), '--port', $Port,
                         '--seconds', "$DurationSeconds", '--output', $captureDirectory)
        if ($ResetOnOpen) { $captureArgs += '--reset-on-open' }
        Write-Output "Serial evidence: $captureDirectory"
        Invoke-Checked $venvPython $captureArgs
    }
}
