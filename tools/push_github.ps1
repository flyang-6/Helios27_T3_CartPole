# Push D:\T3_Sim to a GitHub repository, retrying because the network is flaky.
# Usage:
#   powershell -ExecutionPolicy Bypass -File tools\push_github.ps1 -Repo Helios27_T3_CartPole
#   powershell -ExecutionPolicy Bypass -File tools\push_github.ps1 -Repo Helios27_T3_CartPole -User flyang-6
param(
    [Parameter(Mandatory = $true)][string]$Repo,
    [string]$User = 'flyang-6',
    [int]$Retries = 8,
    [int]$DelaySeconds = 5
)

$ErrorActionPreference = 'Stop'
Set-Location 'D:\T3_Sim'

$url = "https://github.com/$User/$Repo.git"

Write-Output "remote : $url"
$existing = git remote 2>$null
if ($existing -contains 'origin') {
    git remote set-url origin $url
    Write-Output 'remote origin updated'
} else {
    git remote add origin $url
    Write-Output 'remote origin added'
}

for ($i = 1; $i -le $Retries; $i++) {
    Write-Output ""
    Write-Output "attempt $i / $Retries ..."
    git push -u origin main
    if ($LASTEXITCODE -eq 0) {
        Write-Output ""
        Write-Output "PUSH OK -> $url"
        Write-Output "check: git log --oneline -3"
        exit 0
    }
    Write-Output "push failed (exit $LASTEXITCODE), retrying in $DelaySeconds s"
    Start-Sleep -Seconds $DelaySeconds
}

Write-Output ""
Write-Output "PUSH FAILED after $Retries attempts."
Write-Output "If the error is 'Connection was reset' the network is blocking GitHub;"
Write-Output "fall back to Gitee:  git remote set-url origin https://gitee.com/<user>/<repo>.git"
exit 1
