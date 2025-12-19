Set-Location -Path $PSScriptRoot
sam build
sam deploy --stack-name callstorm-dev --capabilities CAPABILITY_NAMED_IAM