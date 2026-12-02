# Regenera los diagramas UML (PNG y SVG) a partir de los .puml.
# Uso: powershell -ExecutionPolicy Bypass -File docs\uml\render.ps1 [-Jar ruta\plantuml.jar]
param([string]$Jar = "$env:TEMP\plantuml.jar")

$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not (Test-Path $Jar)) {
    Write-Error "No se encontro plantuml.jar en $Jar. Descargalo de https://plantuml.com/download"
    exit 1
}
New-Item -ItemType Directory -Force "$aqui\png", "$aqui\svg" | Out-Null
$fuentes = Get-ChildItem "$aqui\*.puml"
java -jar $Jar -charset UTF-8 -tpng -o png $fuentes.FullName
java -jar $Jar -charset UTF-8 -tsvg -o svg $fuentes.FullName
Write-Host "Listo: $($fuentes.Count) diagramas en png/ y svg/"
