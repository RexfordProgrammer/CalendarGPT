Set-Location -Path $PSScriptRoot
Set-Location -Path (Join-Path $PSScriptRoot "frontend")

Start-Process powershell -ArgumentList '-Command', 'npm run dev'

Start-Process powershell -ArgumentList @(
    '-NoExit',
    '-Command',
    "Set-Location `"$PSScriptRoot`"; python aws-sam/lambdas/local_websocket.py"
)
