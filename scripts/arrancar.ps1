# Arranque de VocAccion en Windows (Windows PowerShell 5.1 y pwsh 7).
# Uso: .\scripts\arrancar.ps1 [-SoloComprobar]
# Este archivo usa solo ASCII: PowerShell 5.1 lee mal un UTF-8 sin BOM.
[CmdletBinding()]
param(
    [switch]$SoloComprobar
)

# Los programas externos se revisan con $LASTEXITCODE; los cmdlets usan -ErrorAction Stop.
$ErrorActionPreference = 'Continue'

function Stop-Arranque {
    param([string]$Mensaje)
    Write-Host "ERROR: $Mensaje" -ForegroundColor Red
    exit 1
}

# Devuelve el comando (ejecutable y argumentos) de un Python del sistema, o $null.
function Find-Python {
    $candidatos = @(
        @{ Nombre = 'py'; Opciones = @('-3.13') },
        @{ Nombre = 'python'; Opciones = @() }
    )
    foreach ($candidato in $candidatos) {
        if (-not (Get-Command $candidato.Nombre -ErrorAction SilentlyContinue)) { continue }
        $opciones = $candidato.Opciones
        & $candidato.Nombre @opciones -c 'import sys' 2>$null
        if ($LASTEXITCODE -eq 0) { return $candidato }
    }
    return $null
}

$raiz = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $raiz
try {
    if (-not (Get-Command swipl -ErrorAction SilentlyContinue)) {
        Stop-Arranque ("no se encontro swipl (SWI-Prolog) en el PATH. " +
            "Instalalo desde https://www.swi-prolog.org/download/stable y agrega la carpeta " +
            "...\swipl\bin al PATH. Despues abre una terminal nueva.")
    }

    $pythonVenv = Join-Path $raiz '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath '.venv')) {
        $python = Find-Python
        if ($null -eq $python) {
            Stop-Arranque 'no se encontro Python. Instala Python 3.13 desde https://www.python.org/downloads/'
        }
        $opciones = $python.Opciones
        # El mismo minimo que PYTHON_MINIMO en verificar_entorno.py, que aun no puede
        # ejecutarse aqui porque necesita las dependencias instaladas.
        & $python.Nombre @opciones -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'
        if ($LASTEXITCODE -ne 0) {
            Stop-Arranque 'la version de Python es anterior a 3.11. Instala Python 3.13.'
        }
        Write-Host 'Creando el entorno virtual .venv ...'
        & $python.Nombre @opciones -m venv .venv
        if ($LASTEXITCODE -ne 0) { Stop-Arranque 'no se pudo crear .venv.' }
    }
    if (-not (Test-Path -LiteralPath $pythonVenv)) {
        Stop-Arranque '.venv esta incompleto. Borra la carpeta .venv y vuelve a ejecutar.'
    }

    # Versiones exactas con hashes (T12, D119); la lista de directas solo sirve para regenerar el lock.
    $lock = Join-Path $raiz 'requirements.lock.txt'
    if (-not (Test-Path -LiteralPath $lock)) {
        Stop-Arranque ('falta requirements.lock.txt. Vuelve a descargar el repositorio ' +
            '(o regeneralo como indica el README, seccion Desarrollo).')
    }
    Write-Host 'Instalando dependencias desde requirements.lock.txt (la primera vez tarda) ...'
    & $pythonVenv -m pip install --disable-pip-version-check --quiet --require-hashes -r "$lock"
    if ($LASTEXITCODE -ne 0) {
        Stop-Arranque ('pip no pudo instalar requirements.lock.txt. Revisa la conexion a internet; ' +
            'si el error habla de hashes, mira "Problemas frecuentes" en el README.')
    }

    if (-not (Test-Path -LiteralPath '.env')) {
        try {
            Copy-Item -LiteralPath '.env.example' -Destination '.env' -ErrorAction Stop
        } catch {
            Stop-Arranque 'no se pudo crear .env a partir de .env.example.'
        }
        Write-Host 'Se creo .env a partir de .env.example (GEMINI_MODE=off).'
    }

    & $pythonVenv scripts\verificar_entorno.py
    if ($LASTEXITCODE -ne 0) { Stop-Arranque 'la verificacion del entorno fallo (ver tabla).' }

    # Python crea la carpeta de RUTA_SESIONES e imprime el puerto del primer origen CORS local.
    $codigo = 'from urllib.parse import urlsplit; ' +
        'from backend.app.settings import cargar_settings; ' +
        's = cargar_settings(); ' +
        's.ruta_sesiones.parent.mkdir(parents=True, exist_ok=True); ' +
        'urls = [urlsplit(o) for o in s.lista_origenes_cors]; ' +
        'print(next((u.port or 80 for u in urls if u.hostname in (''127.0.0.1'', ''localhost'')), 8000))'
    $puerto = & $pythonVenv -c $codigo
    if ($LASTEXITCODE -ne 0) { Stop-Arranque 'no se pudo leer la configuracion.' }

    $url = "http://127.0.0.1:$puerto"
    if ($SoloComprobar) {
        Write-Host "Comprobacion correcta. Sin -SoloComprobar la aplicacion queda en $url"
        exit 0
    }
    Write-Host "Abre $url en el navegador. Ctrl+C detiene el servidor."
    & $pythonVenv -m uvicorn backend.app.main:app --host 127.0.0.1 --port $puerto
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
