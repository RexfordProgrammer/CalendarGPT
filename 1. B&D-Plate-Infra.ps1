Set-Location -Path $PSScriptRoot
Set-Location (Join-Path $PSScriptRoot 'aws-sam')

# sam build --use-container
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    @"
    Remove-Item .aws-sam -r
    sam build --template-file plates/callstorm-infra.yaml
    sam deploy --stack-name callstorm-infra --template-file .aws-sam/build/template.yaml --capabilities CAPABILITY_NAMED_IAM --parameter-overrides CertificateArn=arn:aws:acm:us-east-1:324037305290:certificate/d9764156-bcb1-40d9-8318-565a5fdf540e
"@
)
