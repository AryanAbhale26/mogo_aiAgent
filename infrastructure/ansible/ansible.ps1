# Runs any Ansible command inside the mogo-ansible container.
# Usage (from infrastructure\ansible):  .\ansible.ps1 ansible lab -m ping
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]] $Command
)

# -it needs a real terminal; skip it when run from a script or tool.
$tty = if ([Console]::IsInputRedirected) { '--rm' } else { '-it' }

docker run --rm $tty `
    -v "${PSScriptRoot}:/ansible" `
    -v "${PSScriptRoot}\..\..\deployment:/deployment:ro" `
    -v "$HOME\.ssh\Practice.pem:/keys/Practice.pem:ro" `
    -v mogo-ansible-ssh:/root/.ssh `
    -e ANSIBLE_CONFIG=/ansible/ansible.cfg `
    -w /ansible `
    mogo-ansible @Command