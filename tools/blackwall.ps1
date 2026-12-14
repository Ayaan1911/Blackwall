param(
    [ValidateSet('Setup', 'Build', 'Ports', 'Probe', 'Upload', 'Monitor')]
    [string]$Action = 'Build',
    [ValidateSet('serial_smoke', 'i2c_smoke', 'oled_smoke')]
    [string]$Environment = 'serial_smoke',
    [ValidatePattern('^COM[1-9][0-9]*$')][string]$Port,
    [string]$Python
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
$env:PLATFORMIO_SETTING_CHECK_PLATFORMIO_INTERVAL = '0'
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
}
