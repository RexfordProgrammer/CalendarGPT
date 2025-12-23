Set-Location -Path $PSScriptRoot
Set-Location (Join-Path $PSScriptRoot 'frontend')

$env:VITE_WS_URL = "wss://ws.rexdorchester.com"
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    @"
    npm run build
    npm run preview
"@
)


