# Полная проверка проекта с коротким выводом: одна строка на шаг,
# подробности печатаются только при ошибке.
# Запуск из любой папки: powershell -ExecutionPolicy Bypass -File scripts\check.ps1

$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
$env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
            [Environment]::GetEnvironmentVariable('Path', 'User')
$python = Join-Path $root 'backend\.venv\Scripts\python.exe'
$failed = 0

function Invoke-Step {
    param([string]$Name, [string]$Dir, [scriptblock]$Command, [scriptblock]$Summary)
    Push-Location $Dir
    $output = & $Command 2>&1 | ForEach-Object { "$_" }
    $code = $LASTEXITCODE
    Pop-Location
    if ($code -eq 0) {
        Write-Output ("OK    {0}: {1}" -f $Name, (& $Summary $output))
    } else {
        $script:failed++
        Write-Output ("FAIL  {0}" -f $Name)
        # последние строки обычно содержат суть ошибки
        $output | Where-Object { $_.Trim() } | Select-Object -Last 40 | ForEach-Object { "      $_" }
    }
}

Invoke-Step 'backend tests' (Join-Path $root 'backend') {
    & $python manage.py test -v 1 --noinput
} { param($o) ($o | Select-String '^Ran ').Line }

Invoke-Step 'migrations' (Join-Path $root 'backend') {
    & $python manage.py makemigrations --check --dry-run
} { 'нет несозданных миграций' }

Invoke-Step 'frontend build' (Join-Path $root 'frontend') {
    npm run build --silent
} { param($o) ($o | Select-String 'built in' | Select-Object -Last 1).Line.Trim() }

Invoke-Step 'frontend lint' (Join-Path $root 'frontend') {
    npm run lint --silent
} {
    param($o)
    # предупреждение про fast refresh в auth.tsx известно и безвредно
    $warnings = $o | Select-String 'warning' | Where-Object { $_ -notmatch 'only-export-components' }
    if ($warnings) { "предупреждения:`n" + ($warnings -join "`n") } else { 'без замечаний' }
}

if ($failed) { Write-Output "Итог: ошибок - $failed"; exit 1 }
Write-Output 'Итог: всё в порядке'
