Set-Location -Path $PSScriptRoot
Set-Location (Join-Path $PSScriptRoot 'frontend')

# $env:VITE_WS_URL = "wss://rexdorchester.com"
# npm run build
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    @"
    npm run preview
"@
)


