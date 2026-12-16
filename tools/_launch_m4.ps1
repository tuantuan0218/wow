# M4 端到端一键发射器（前台挂机模式——前置：操作者已离开电脑）
# 用法: pwsh -File tools\_launch_m4.ps1 [最大步数=300]
# 停止: Ctrl+F12 全局热键
param([int]$MaxSteps = 300)
$ErrorActionPreference = 'Continue'
[Console]::OutputEncoding = [Text.Encoding]::UTF8

# 1) adapter（8765 死则重启）
try { Invoke-RestMethod 'http://127.0.0.1:8765/health' -TimeoutSec 3 | Out-Null; "[1] adapter 已活" }
catch {
    $env:MODEL_API_URL='http://127.0.0.1:8765'; $env:ADAPTER_ACTION_POLICY='assisted'
    $env:ADAPTER_MODEL='qwen3.8-27b'; $env:ADAPTER_SEND_IMAGE='1'; $env:ADAPTER_MAX_TOKENS='1600'
    Start-Process -FilePath 'D:\tdsh\lumine2\client\.venv314\Scripts\python.exe' `
        -ArgumentList '-u','D:\tdsh\lumine2\tools_stub\tuan_adapter.py' `
        -WorkingDirectory 'D:\tdsh\lumine2\tools_stub' `
        -RedirectStandardOutput 'D:\tdsh\lumine2\tools_stub\m4_adapter_out.log' `
        -RedirectStandardError 'D:\tdsh\lumine2\tools_stub\m4_adapter_err.log'
    Start-Sleep 3
    "[1] adapter 已重启 (8765)"
}

# 2) PBPOS 基线
$wow = Get-Process Wow -ErrorAction SilentlyContinue
if (-not $wow) { "[!!] Wow 未运行"; exit 1 }
$pid_wow = $wow.Id
$baseline = & I:\Python314\python.exe -X utf8 -c "import sys; sys.path.insert(0, r'D:\tdsh\wow\tools'); import pbread; print(pbread.GlobalReader($pid_wow).read_string('PBPOS'))"
@{ pid = $pid_wow; baseline = $baseline; ts = (Get-Date -Format o); max_steps = $MaxSteps } |
    ConvertTo-Json | Set-Content 'D:\tdsh\wow\tools\_m4_baseline.json' -Encoding utf8
"[2] 基线: pid=$pid_wow PBPOS=$baseline (存 _m4_baseline.json)"

# 3) 客户端发射（10s 后接管，300 步 ~30 分钟，Ctrl+F12 停）
$env:MODEL_API_URL='http://127.0.0.1:8765'; $env:LUMINE_BG_INPUT='0'
$run = "execution_data\m4_run_$(Get-Random).jsonl"
Start-Process -FilePath 'D:\tdsh\lumine2\client\.venv314\Scripts\python.exe' `
    -ArgumentList 'run.py','--process-name','Wow.exe','--game','wow_test_cn','--start-delay','10',`
                  "--max-steps",$MaxSteps,"--execution-data-path",$run `
    -WorkingDirectory 'D:\tdsh\lumine2\client' `
    -RedirectStandardOutput 'D:\tdsh\lumine2\tools_stub\m4_client_out.log' `
    -RedirectStandardError 'D:\tdsh\lumine2\tools_stub\m4_client_err.log'
"[3] 客户端已发射 (max_steps=$MaxSteps, log=$run) — 10 秒后接管，Ctrl+F12 停"
"[4] 验收: 10 分钟后对比 PBPOS（pbread）+ execution_data 步数 + 用户视觉确认"
