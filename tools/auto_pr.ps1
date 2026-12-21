# auto_pr.ps1 - Finish-task automation: commit -> task branch -> push -> open PR.
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File tools\auto_pr.ps1 -Title "task name"
#   ... -RepoPath D:\wow [-Base main] [-Quiet] [-InstallHook] [-UninstallHook]
# Token resolution: $env:GITHUB_TOKEN first, then git credential helper (GCM).
# If PR API fails (no permission, e.g. inner wow repo), prints compare URL as browser fallback.

param(
    [string]$RepoPath = ".",
    [string]$Title = "",
    [string]$Base = "main",
    [switch]$Quiet,
    [switch]$NoCommit,
    [switch]$InstallHook,
    [switch]$UninstallHook
)

$ErrorActionPreference = "Stop"

function Write-Info([string]$msg) { if (-not $Quiet) { Write-Host $msg } }
function Write-Step([string]$msg) { if (-not $Quiet) { Write-Host "==> $msg" } }

# Safe git runner: captures stderr without letting PS 5.1 turn it into a terminating error.
function Run-Git([string[]]$GitArgs) {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $out = & git @GitArgs 2>&1
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prev
    }
    $lines = @($out | ForEach-Object { "$_" })
    return @{ Out = $lines; Code = $code }
}

# ---------- locate repo ----------
$gitArgs = @("-C", $RepoPath)
$r = Run-Git (@($gitArgs) + @("rev-parse", "--show-toplevel"))
$top = ($r.Out | Select-Object -First 1)
if ($r.Code -ne 0) { throw "Not a git repository: $RepoPath" }
$RepoDir = $top.Trim()
$gitArgs = @("-C", $RepoDir)
Write-Step "repo: $RepoDir"

# ---------- hook install/uninstall ----------
$hookPath = Join-Path (Join-Path $RepoDir ".git") "hooks"
if (-not (Test-Path $hookPath)) { New-Item -ItemType Directory -Path $hookPath | Out-Null }
$hookFile = Join-Path $hookPath "post-commit"

if ($InstallHook) {
    $hookBody = @'
#!/bin/sh
# auto_pr post-commit hook: silently push current branch + ensure PR.
# Skips itself while auto_pr is committing (recursion guard).
if [ "$AUTO_PR_ACTIVE" = "1" ]; then exit 0; fi
PR_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)"
if [ -z "$PR_ROOT" ]; then exit 0; fi
powershell.exe -NoProfile -ExecutionPolicy Bypass \
    -File "$PR_ROOT/tools/auto_pr.ps1" -RepoPath "$PR_ROOT" -Quiet -NoCommit >/dev/null 2>&1
exit 0
'@
    Set-Content -Path $hookFile -Value $hookBody -Encoding ASCII
    Write-Info "hook installed: $hookFile"
    exit 0
}
if ($UninstallHook) {
    if (Test-Path $hookFile) { Remove-Item $hookFile -Force; Write-Info "hook removed" }
    exit 0
}

# ---------- helpers ----------
function Get-GhToken {
    if ($env:GITHUB_TOKEN) { return $env:GITHUB_TOKEN }
    $in = "protocol=https`nhost=github.com`n"
    $out = $in | git credential fill 2>$null | ForEach-Object { "$_" }
    if ($out) {
        foreach ($l in $out) { if ($l -like "password=*") { return $l.Substring(9) } }
    }
    return $null
}

function Get-OriginOwnerRepo {
    $r = Run-Git (@($gitArgs) + @("remote", "get-url", "origin"))
    if ($r.Code -ne 0) { return $null }
    $url = ($r.Out | Select-Object -First 1)
    if ($url -match "github\.com[/:]([^/]+)/([^/]+?)(\.git)?/?$") {
        return @{ Owner = $Matches[1]; Repo = $Matches[2]; Url = $url }
    }
    return $null
}

# ---------- gather changes ----------
$branch = ((Run-Git (@($gitArgs) + @("rev-parse", "--abbrev-ref", "HEAD"))).Out | Select-Object -First 1).Trim()
Write-Step "current branch: $branch"

$dirty = (Run-Git (@($gitArgs) + @("status", "--porcelain"))).Out
$haveChanges = ($dirty.Count -gt 0) -and (($dirty -join "").Trim().Length -gt 0)

# main -> cut a task branch before committing (PR flow never commits straight to main)
$taskBranch = $branch
if ($branch -eq $Base -and ($haveChanges -or -not $NoCommit)) {
    $slug = ($Title -replace "[^A-Za-z0-9-_]", "-")
    if ($slug.Length -gt 24) { $slug = $slug.Substring(0, 24) }
    $slug = $slug.Trim("-")
    if ($slug.Length -eq 0) { $slug = "task" }
    $taskBranch = "task/$slug-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
    Write-Step "cut task branch: $taskBranch"
    $r = Run-Git (@($gitArgs) + @("checkout", "-b", $taskBranch))
    if ($r.Code -ne 0) { throw "failed to create branch $taskBranch`n$($r.Out -join "`n")" }
}

if ($haveChanges -and -not $NoCommit) {
    Write-Step "staging all changes"
    Run-Git (@($gitArgs) + @("add", "-A")) | Out-Null
    $msg = "task: " + $(if ($Title) { $Title } else { "auto commit" }) + " @ " + (Get-Date -Format "yyyy-MM-dd HH:mm:ss")
    $env:AUTO_PR_ACTIVE = "1"
    $r = Run-Git (@($gitArgs) + @("commit", "-m", $msg))
    Remove-Item Env:\AUTO_PR_ACTIVE -ErrorAction SilentlyContinue
    if ($r.Code -ne 0) { throw "commit failed`n$($r.Out -join "`n")" }
    Write-Step "committed: $msg"
} elseif (-not $haveChanges) {
    Write-Step "no uncommitted changes"
}

# ---------- push ----------
Write-Step "push $taskBranch -> origin"
$upstreamExists = ((Run-Git (@($gitArgs) + @("ls-remote", "--heads", "origin", $taskBranch))).Out.Count -gt 0)
$pushArgs = @("push")
if (-not $upstreamExists) { $pushArgs += "-u" }
$r = Run-Git (@($gitArgs) + $pushArgs + @("origin", $taskBranch))
$r.Out | ForEach-Object { Write-Info "    $_" }
if ($r.Code -ne 0) { throw "push failed for $taskBranch" }

# ---------- open PR ----------
# On the base branch itself: push only, no PR (head==base is invalid).
if ($taskBranch -eq $Base) {
    Write-Info "on base branch '$Base'; pushed only, PR step skipped."
    "TIME=" + (Get-Date -Format "yyyy-MM-dd HH:mm:ss") + " BRANCH=$Base ACTION=push-only" | Set-Content (Join-Path $RepoDir ".git\auto_pr_last.txt") -Encoding UTF8
    exit 0
}
$or = Get-OriginOwnerRepo
if ($or -eq $null) {
    Write-Info "origin is not a GitHub remote; push done, PR step skipped."
    exit 0
}
$owner = $or.Owner; $repo = $or.Repo
$prTitle = $(if ($Title) { $Title } else { "task: auto " + (Get-Date -Format "yyyy-MM-dd HH:mm") })
$prBody = "Auto-generated by tools/auto_pr.ps1.`n- branch: ``$taskBranch```n- base: ``$Base```n- time: " + (Get-Date -Format "yyyy-MM-dd HH:mm:ss")

# skip if a PR for this head already exists
$tok = Get-GhToken
$headers = @{ "User-Agent" = "auto_pr"; "Accept" = "application/vnd.github+json" }
if ($tok) { $headers["Authorization"] = "token $tok" }

$existing = $null
try {
    $q = "https://api.github.com/repos/$owner/$repo/pulls?head=$($owner):$($taskBranch -replace '/','%2F')&state=open"
    $existing = Invoke-RestMethod -Uri $q -Headers $headers -ErrorAction Stop
} catch { }

if ($existing -and $existing.Count -gt 0) {
    $url = $existing[0].html_url
    Write-Info "PR already open: $url"
    Write-Info "RESULT_PR_URL=$url"
    exit 0
}

$compareUrl = "https://github.com/$owner/$repo/compare/$Base...$taskBranch?expand=1"
$lastFile = Join-Path $RepoDir ".git\auto_pr_last.txt"
try {
    $bodyObj = @{ title = $prTitle; head = $taskBranch; base = $Base; body = $prBody }
    $json = ConvertTo-Json $bodyObj -Depth 3
    $pr = Invoke-RestMethod -Method Post -Uri "https://api.github.com/repos/$owner/$repo/pulls" -Headers $headers -Body $json -ContentType "application/json; charset=utf-8"
    Write-Info "PR opened: $($pr.html_url)"
    Write-Info "RESULT_PR_URL=$($pr.html_url)"
    "TIME=" + (Get-Date -Format "yyyy-MM-dd HH:mm:ss") + " BRANCH=$taskBranch PR=$($pr.html_url)" | Set-Content $lastFile -Encoding UTF8
    exit 0
} catch {
    $code = ""
    try { $code = [int]$_.Exception.Response.StatusCode } catch { }
    Write-Info "PR API failed (HTTP $code). Browser fallback compare URL:"
    Write-Info $compareUrl
    "TIME=" + (Get-Date -Format "yyyy-MM-dd HH:mm:ss") + " BRANCH=$taskBranch PR=pending-manual URL=$compareUrl" | Set-Content $lastFile -Encoding UTF8
    if (-not $Quiet) {
        try { Start-Process $compareUrl } catch { }
    }
    Write-Info "RESULT_PR_URL=$compareUrl"
    exit 0
}
