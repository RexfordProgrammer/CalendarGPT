Set-Location -Path $PSScriptRoot
Set-Location (Join-Path $PSScriptRoot 'frontend')

$env:VITE_WS_URL = "wss://wkrhpefmw3.execute-api.us-east-1.amazonaws.com/prod"
npm run build
npm run preview
