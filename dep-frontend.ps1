# Stop on error

$FrontendFolder = Join-Path $PSScriptRoot 'frontend'
$env:VITE_WS_URL = "wss://ws.rexdorchester.com"
npm run build

Set-Location -Path $FrontendFolder

# Find the right name using 
$ErrorActionPreference = "Stop"

$BucketName = "rexdorchester.com"
$BuildDir = Join-Path $FrontendFolder "dist"

Write-Host " Deploying contents of $BuildDir to s3://$BucketName"

# Replace all contents in the bucket with dist/
aws s3 sync $BuildDir "s3://$BucketName" --delete --exact-timestamps