# Starts the lab server (if stopped) and writes its current public IP into
# inventory\lab.ini, so Ansible always points at the right address.
# Usage (from infrastructure\ansible):  .\start-lab.ps1

$ErrorActionPreference = 'Stop'
$name = 'mogo-lab-server'

# Find the server by its Name tag (set by Terraform), whatever its state.
$id = aws ec2 describe-instances `
    --filters "Name=tag:Name,Values=$name" "Name=instance-state-name,Values=pending,running,stopping,stopped" `
    --query "Reservations[0].Instances[0].InstanceId" `
    --output text
if (-not $id -or $id -eq 'None') { throw "No server tagged $name found." }

Write-Host "Starting $id (no-op if already running)..."
aws ec2 start-instances --instance-ids $id | Out-Null
aws ec2 wait instance-running --instance-ids $id

# A stopped-then-started server gets a NEW public IP, so look it up every time.
$ip = aws ec2 describe-instances --instance-ids $id `
    --query "Reservations[0].Instances[0].PublicIpAddress" `
    --output text

Set-Content "$PSScriptRoot\inventory\lab.ini" "[lab]`nmogo-lab ansible_host=$ip" -Encoding ascii
Write-Host "Server $id is running at $ip - inventory\lab.ini updated."
