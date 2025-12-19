Set-Location -Path $PSScriptRoot

$env:VITE_WS_URL = "wss://kshagoni79.execute-api.us-east-1.amazonaws.com/prod"
npm run build
npm run preview
