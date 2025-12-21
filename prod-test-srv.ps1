Set-Location -Path $PSScriptRoot
Set-Location (Join-Path $PSScriptRoot 'frontend')

$env:VITE_WS_URL = "wss://ws.rexdorchester.com"
npm run build
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    @"
    npm run preview
"@
)


