Set-Location -Path $PSScriptRoot
Set-Location (Join-Path $PSScriptRoot 'aws-sam')

# sam build --use-container
sam build
sam deploy --stack-name callstorm-dev --capabilities CAPABILITY_NAMED_IAM
