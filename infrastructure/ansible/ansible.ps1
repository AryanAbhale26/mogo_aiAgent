# Runs any Ansible command inside the mogo-ansible container.
# Usage (from infrastructure\ansible):  .\ansible.ps1 ansible lab -m ping
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]] $Command
)

docker run --rm -it `
    -v "${PSScriptRoot}:/ansible" `
    -v "${PSScriptRoot}\..\..\deployment:/deployment:ro" `
    -v "$HOME\.ssh\Practice.pem:/keys/Practice.pem:ro" `
    -v mogo-ansible-ssh:/root/.ssh `
    -e ANSIBLE_CONFIG=/ansible/ansible.cfg `
    -w /ansible `
    mogo-ansible @Command