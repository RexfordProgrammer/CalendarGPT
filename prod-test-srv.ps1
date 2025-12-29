Set-Location -Path $PSScriptRoot
Set-Location (Join-Path $PSScriptRoot 'frontend')

$env:VITE_WS_URL = "wss://ws.rexai.info"
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    @"
    npm run build
    npm run preview
"@
)


