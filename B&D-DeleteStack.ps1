Set-Location -Path $PSScriptRoot
Set-Location (Join-Path $PSScriptRoot 'aws-sam')

# sam build --use-container
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    @"
    Remove-Item .aws-sam -r
    aws cloudformation delete-stack --stack-name callstorm-infra
    aws cloudformation delete-stack --stack-name callstorm-data
    aws cloudformation delete-stack --stack-name callstorm-roles
    aws cloudformation delete-stack --stack-name callstorm-lambdas-stable
    aws cloudformation delete-stack --stack-name callstorm-lambdas-dev
    aws cloudformation delete-stack --stack-name callstorm-oauth

"@
)