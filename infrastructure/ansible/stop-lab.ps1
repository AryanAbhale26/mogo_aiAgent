# Stops the lab server to save money. The disk (and the kind cluster on it)
# is kept; the public IP is released and will change on the next start.
# Usage (from infrastructure\ansible):  .\stop-lab.ps1

$ErrorActionPreference = 'Stop'
$name = 'mogo-lab-server'

$id = aws ec2 describe-instances `
    --filters "Name=tag:Name,Values=$name" "Name=instance-state-name,Values=running" `
    --query "Reservations[0].Instances[0].InstanceId" `
    --output text
if (-not $id -or $id -eq 'None') { Write-Host "$name is not running."; return }

aws ec2 stop-instances --instance-ids $id | Out-Null
aws ec2 wait instance-stopped --instance-ids $id
Write-Host "Server $id stopped."
