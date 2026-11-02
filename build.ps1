# build.ps1 - empaqueta la app con PyInstaller en un solo .exe y lo comprime en un .zip
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
}

# La interfaz (HTML/CSS/JS, Leaflet y fuentes) viaja dentro del .exe. tkinter ya no se usa:
# se excluye porque matplotlib intentaria incluirlo.
& $python -m PyInstaller --clean --noconfirm --onefile --windowed `
    --add-data "validator_app\web;validator_app\web" `
    --exclude-module tkinter `
    --name "JSConnect-Win-Coverage" main.py
if ($LASTEXITCODE -ne 0) {
    throw "No se pudo construir el ejecutable."
}

Write-Host ""
Write-Host "Listo: dist\JSConnect-Win-Coverage.exe"

# El .zip es lo que se envia (WhatsApp, correo): evita que el exe sea bloqueado o abierto
# desde una carpeta temporal.
$zip = Join-Path $root "dist\JSConnect-Win-Coverage.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path (Join-Path $root "dist\JSConnect-Win-Coverage.exe") -DestinationPath $zip
Write-Host "Listo: dist\JSConnect-Win-Coverage.zip"
