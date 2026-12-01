# Corre las pruebas con cobertura y envia el analisis al SonarQube local.
# Uso: $env:SONAR_TOKEN = "<token>"; .\scripts\sonar.ps1
# Sin tildes en los mensajes: Windows PowerShell 5 lee el archivo como ANSI.
param(
    [string]$SonarHost = "http://host.docker.internal:9000"
)

$proyecto = Split-Path -Parent $PSScriptRoot
Set-Location $proyecto

if (-not $env:SONAR_TOKEN) {
    throw "Falta SONAR_TOKEN. Genera un token en SonarQube y define `$env:SONAR_TOKEN."
}

& .\venv\Scripts\python -m coverage run manage.py test
if ($LASTEXITCODE -ne 0) { throw "Las pruebas fallaron; no se envia el analisis." }
& .\venv\Scripts\python -m coverage xml
if ($LASTEXITCODE -ne 0) { throw "No se pudo generar coverage.xml." }

docker run --rm `
    -e SONAR_HOST_URL=$SonarHost `
    -e SONAR_TOKEN=$env:SONAR_TOKEN `
    -v "${proyecto}:/usr/src" `
    sonarsource/sonar-scanner-cli
if ($LASTEXITCODE -ne 0) { throw "El analisis de SonarQube fallo." }
