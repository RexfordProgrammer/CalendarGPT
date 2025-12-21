Set-Location -Path $PSScriptRoot
Set-Location (Join-Path $PSScriptRoot 'aws-sam')

# sam build --use-container
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    @"
    Remove-Item .aws-sam -r
    sam build --template-file plates/callstorm-lambdas-stable.yaml
    sam deploy --stack-name callstorm-lambdas-stable --resolve-s3 --template-file .aws-sam/build/template.yaml --capabilities CAPABILITY_NAMED_IAM
"@
)
