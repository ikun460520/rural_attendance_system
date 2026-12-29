param(
    [ValidateSet('start', 'stop')]
    [string]$Action = 'start'
)

$ErrorActionPreference = 'Stop'

$Root      = Split-Path -Parent $PSScriptRoot
$Backend   = Join-Path $Root 'backend'
$Frontend  = Join-Path $Root 'frontend'
$LogDir    = Join-Path $Root 'logs'
$ViteJs    = Join-Path $Frontend 'node_modules\vite\bin\vite.js'
$BackendDb = Join-Path $Backend 'instance\welfare.db'

$DshDeps        = Join-Path $env:USERPROFILE '.dsh\dsh-runtimes\dsh-primary-runtime\dependencies'
$NodeFallback   = Join-Path $DshDeps 'node\bin\node.exe'
$PythonFallback = Join-Path $DshDeps 'python\python.exe'

$BackendPort  = 5000
$FrontendPort = 5173

function Find-Executable {
    param([string]$Name, [string]$Fallback)
    $cmd = Get-Command $Name -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandType -eq 'Application' } |
        Select-Object -First 1
    if ($cmd -and (Test-Path -LiteralPath $cmd.Source)) { return $cmd.Source }
    if (Test-Path -LiteralPath $Fallback) { return $Fallback }
    return $null
}

function Get-PortOwners {
    param([int]$Port)
    $conns = Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue
    if (-not $conns) { return @() }
    return @($conns | Select-Object -ExpandProperty OwningProcess -Unique)
}

function Test-ProjectProcess {
    param([int]$ProcessId)
    $cur = Get-CimInstance Win32_Process -Filter ("ProcessId = " + $ProcessId) -ErrorAction SilentlyContinue
    for ($depth = 0; $depth -lt 6 -and $cur; $depth++) {
        $line = [string]$cur.CommandLine
        if ($line -and $line.IndexOf($Root, [StringComparison]::OrdinalIgnoreCase) -ge 0) { return $true }
        if (-not $cur.ParentProcessId -or $cur.ParentProcessId -eq 0) { break }
        $cur = Get-CimInstance Win32_Process -Filter ("ProcessId = " + $cur.ParentProcessId) -ErrorAction SilentlyContinue
    }
    return $false
}

function Stop-OwnedServices {
    $stoppedAny = $false
    $services = @(
        @{ Port = $BackendPort;  Label = '后端服务' },
        @{ Port = $FrontendPort; Label = '前端服务' }
    )
    foreach ($svc in $services) {
        foreach ($ownerPid in (Get-PortOwners $svc.Port)) {
            if (Test-ProjectProcess $ownerPid) {
                & taskkill.exe /PID $ownerPid /T /F 2>&1 | Out-Null
                Write-Host ("  已停止本项目正在运行的" + $svc.Label + "（PID " + $ownerPid + "）")
                $stoppedAny = $true
            }
        }
    }
    if ($stoppedAny) { Start-Sleep -Milliseconds 800 }
    return $stoppedAny
}

function Wait-PortOpen {
    param([int]$Port, [int]$Seconds)
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        $client = New-Object System.Net.Sockets.TcpClient
        try {
            $iar = $client.BeginConnect('127.0.0.1', $Port, $null, $null)
            if ($iar.AsyncWaitHandle.WaitOne(350, $false)) {
                $client.EndConnect($iar)
                return $true
            }
        } catch {
        } finally {
            $client.Close()
        }
        Start-Sleep -Milliseconds 350
    }
    return $false
}

function Show-LogTail {
    param([string]$Path)
    if (Test-Path -LiteralPath $Path) {
        Write-Host ("----- " + (Split-Path -Leaf $Path) + " -----")
        Get-Content -LiteralPath $Path -Tail 15 -Encoding UTF8 -ErrorAction SilentlyContinue |
            ForEach-Object { Write-Host $_ }
    }
}

if (-not (Test-Path -LiteralPath $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}

if ($Action -eq 'stop') {
    Write-Host '正在停止本项目的服务...'
    $stopped = Stop-OwnedServices
    if (-not $stopped) { Write-Host '  当前没有发现本项目的服务在运行。' }
    Write-Host '已停止。'
    exit 0
}

try {
    Write-Host '============================================================'
    Write-Host '    农村公益岗位考勤与补贴管理系统'
    Write-Host '============================================================'
    Write-Host ''

    $stopped = Stop-OwnedServices
    if ($stopped) { Write-Host '  已清理上一次留下的旧服务进程。' }

    foreach ($port in @($BackendPort, $FrontendPort)) {
        $owners = @(Get-PortOwners $port)
        if ($owners.Count -gt 0) {
            throw ("端口 " + $port + " 已被其他程序占用（PID " + ($owners -join ',') + "），请先关闭占用该端口的程序后重试。")
        }
    }

    $Python = Find-Executable -Name 'python' -Fallback $PythonFallback
    $Node   = Find-Executable -Name 'node' -Fallback $NodeFallback
    if (-not $Python) { throw '没有找到可用的 Python 运行环境。' }
    if (-not $Node)   { throw '没有找到可用的 Node.js 运行环境。' }
    if (-not (Test-Path -LiteralPath $ViteJs)) {
        throw '前端依赖不完整（缺少 node_modules\vite）。请先在 frontend 目录执行依赖安装。'
    }
    if (-not (Test-Path -LiteralPath $BackendDb)) {
        Write-Host '首次运行，正在创建数据表并写入演示数据...'
        & $Python (Join-Path $Backend 'run.py') --init
        if ($LASTEXITCODE -ne 0) { throw '演示数据初始化失败。' }
        Write-Host ''
    }

    $env:PYTHONUTF8 = '1'
    $env:PYTHONIOENCODING = 'utf-8'
    $env:PATH = (Split-Path -Parent $Node) + ';' + $env:PATH

    $BeOut = Join-Path $LogDir 'backend.out.log'
    $BeErr = Join-Path $LogDir 'backend.err.log'
    $FeOut = Join-Path $LogDir 'frontend.out.log'
    $FeErr = Join-Path $LogDir 'frontend.err.log'
    foreach ($f in @($BeOut, $BeErr, $FeOut, $FeErr)) {
        if (Test-Path -LiteralPath $f) { Remove-Item -LiteralPath $f -Force -ErrorAction SilentlyContinue }
    }

    Write-Host ("正在启动后端服务（端口 " + $BackendPort + "）...")
    $beArgs = @('-u', (Join-Path $Backend 'run.py'))
    $beProc = Start-Process -FilePath $Python -ArgumentList $beArgs -WorkingDirectory $Backend `
        -WindowStyle Hidden -RedirectStandardOutput $BeOut -RedirectStandardError $BeErr -PassThru
    Set-Content -LiteralPath (Join-Path $LogDir 'backend.pid') -Value $beProc.Id -Encoding ASCII
    if (-not (Wait-PortOpen -Port $BackendPort -Seconds 30)) {
        Show-LogTail $BeOut
        Show-LogTail $BeErr
        throw '后端服务未能在 30 秒内启动。'
    }

    Write-Host ("正在启动前端页面（端口 " + $FrontendPort + "）...")
    $feArgs = @($ViteJs, '--host', '127.0.0.1', '--port', '5173', '--strictPort')
    $feProc = Start-Process -FilePath $Node -ArgumentList $feArgs -WorkingDirectory $Frontend `
        -WindowStyle Hidden -RedirectStandardOutput $FeOut -RedirectStandardError $FeErr -PassThru
    Set-Content -LiteralPath (Join-Path $LogDir 'frontend.pid') -Value $feProc.Id -Encoding ASCII
    if (-not (Wait-PortOpen -Port $FrontendPort -Seconds 30)) {
        Show-LogTail $FeOut
        Show-LogTail $FeErr
        throw '前端页面未能在 30 秒内启动。'
    }

    Start-Sleep -Milliseconds 800
    Write-Host ''
    Write-Host '============================================================'
    Write-Host '    启动成功，正在打开浏览器...'
    Write-Host '    前端地址: http://127.0.0.1:5173'
    Write-Host '    后端地址: http://127.0.0.1:5000'
    Write-Host '------------------------------------------------------------'
    Write-Host '    演示账号'
    Write-Host '    乡镇管理员   admin / admin123'
    Write-Host '    村级专干     supervisor1 / sup123'
    Write-Host '    公益岗人员   zhangsan / 123456'
    Write-Host '============================================================'
    Write-Host '    运行日志保存在项目的 logs 文件夹中。'
    Write-Host '    要停止服务，请双击“停止系统.bat”。'
    Write-Host ''
    Start-Process 'http://127.0.0.1:5173'
    exit 0
} catch {
    Write-Host ''
    Write-Host ('[启动失败] ' + $_.Exception.Message)
    Write-Host '正在清理本次已启动的进程，避免残留在后台...'
    Stop-OwnedServices | Out-Null
    exit 1
}
