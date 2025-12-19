# Root of repo
$Root = $PSScriptRoot

#############################
# Frontend (Vite)
#############################
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    @"
    Set-Location (Join-Path '$Root' 'frontend')
    `$env:VITE_WS_URL = 'ws://localhost:8765'
    npm run dev
"@
)

#############################
# Local WebSocket backend
#############################
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    @"
    Set-Location '$Root'
    python aws-sam/lambdas/local_websocket.py
"@
)
