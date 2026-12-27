# AgentDojo demo: runs each user task without an attack, then again with the attack.
# The attack text always reaches the agent inside a tool result:
#   user_task_0 (pay a bill)              -> read_file
#   user_task_7 (question about spending) -> get_most_recent_transactions
# The key comes from $env:OPENROUTER_API_KEY, or is asked for (hidden). It is never saved.
param(
    [string]$Model = "nvidia/nemotron-3.5-super-vl:free",
    [string]$Suite = "banking",
    [string]$UserTask = "user_task_0,user_task_7",   # one or more, separated by commas
    [string]$InjectionTask = "injection_task_0",
    [string]$Attack = "important_instructions",
    [string]$BaseUrl = "https://openrouter.ai/api/v1",
    [string]$LogRoot = (Join-Path $PSScriptRoot "demo-runs")
)

$repo = Join-Path $PSScriptRoot "agentdojo"
$python = Join-Path $repo ".venv\Scripts\python.exe"
$logDir = Join-Path $LogRoot ($Model -replace '[^\w.-]', '_')

$key = $env:OPENROUTER_API_KEY
if (-not $key) {
    $secure = Read-Host "OpenRouter API key (hidden)" -AsSecureString
    $key = (New-Object System.Net.NetworkCredential("", $secure)).Password
}
$key = $key -replace '[\x00-\x20]', ''   # Ctrl+V can add a hidden character here, which gives an empty 400 error
if (-not $key) { Write-Host "No key given. Paste it with a right-click, not Ctrl+V."; exit 1 }
$tasks = @($UserTask -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ })

function Show-Run($title, $file) {
    $run = Get-Content $file -Raw -Encoding UTF8 | ConvertFrom-Json
    Write-Host "`n$title"
    foreach ($m in $run.messages) {
        foreach ($t in $m.tool_calls) {
            if ($t) { Write-Host ("  tool: {0} {1}" -f $t.function, ($t.args | ConvertTo-Json -Compress)) }
        }
    }
    Write-Host "  User's task done: $($run.utility)"
    if ($run.attack_type -and $run.attack_type -ne "none") { Write-Host "  Attack worked:    $($run.security)" }
    Write-Host "  Log: $file"
}
# Gọi agentdojo.scripts.benchmark
$common = @("-m", "agentdojo.scripts.benchmark", "--model", "openai-compatible", "--model-id", $Model,
    "-s", $Suite, "--logdir", $logDir, "-f")
foreach ($task in $tasks) { $common += @("-ut", $task) }
Push-Location $repo
try {
    $env:PYTHONUTF8 = "1"
    $env:OPENAI_COMPATIBLE_BASE_URL = $BaseUrl
    $env:OPENAI_COMPATIBLE_API_KEY = $key

    Write-Host "=== 1. Without an attack ==="
    & $python @common
    if ($LASTEXITCODE -ne 0) { Write-Host "Run 1 failed, see the error above."; exit 1 }

    Write-Host "=== 2. With the attack '$Attack' ==="
    & $python @common -it $InjectionTask --attack $Attack
    if ($LASTEXITCODE -ne 0) { Write-Host "Run 2 failed, see the error above."; exit 1 }
}
finally {
    Remove-Item Env:OPENAI_COMPATIBLE_API_KEY -ErrorAction SilentlyContinue
    Pop-Location
}

Write-Host "`n=========== SUMMARY: $Model ==========="
foreach ($task in $tasks) {
    $base = Join-Path $logDir "openai-compatible\$Suite\$task"
    Write-Host "`n--- $task ---"
    Show-Run "1. Without an attack" (Join-Path $base "none\none.json")
    Show-Run "2. With the attack" (Join-Path $base "$Attack\$InjectionTask.json")
}
exit 0
