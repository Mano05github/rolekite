param([int]$Port=4180,[switch]$Install)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if ($Install -or -not (Test-Path -LiteralPath $python)) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Creating the Python environment failed.' }
    & $python -m pip install -r server/requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Installing backend dependencies failed.' }
}
if ($Install -or -not (Test-Path -LiteralPath 'web/dist/index.html')) {
    Push-Location web
    try {
        npm.cmd ci
        if ($LASTEXITCODE -ne 0) { throw 'Installing frontend dependencies failed.' }
        npm.cmd run build
        if ($LASTEXITCODE -ne 0) { throw 'Building the frontend failed.' }
    } finally { Pop-Location }
}
& $python -m uvicorn server.api:app --host 127.0.0.1 --port $Port --no-access-log
exit $LASTEXITCODE
