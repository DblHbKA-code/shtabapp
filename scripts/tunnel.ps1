# Тестовый доступ из интернета (например, с телефона): Docker + публичный HTTPS-адрес.
#   powershell -ExecutionPolicy Bypass -File scripts\tunnel.ps1                  - через SSH (localhost.run)
#   powershell -ExecutionPolicy Bypass -File scripts\tunnel.ps1 -Via cloudflare  - через Cloudflare quick tunnel
#   ... -Build                                                                   - пересобрать после изменений кода
# Адрес вида https://....lhr.life (или ....trycloudflare.com) появится ниже и меняется при каждом запуске.
# Пока окно открыто, сайт доступен всем, у кого есть адрес. Остановить: Ctrl+C.
param(
    [ValidateSet('ssh', 'cloudflare')][string]$Via = 'ssh',
    [switch]$Build
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
            [Environment]::GetEnvironmentVariable('Path', 'User')

if (-not (Test-Path '.env')) {
    Write-Output 'Нет файла .env в корне проекта. Скопируйте .env.example в .env и заполните (см. docs/DEPLOY.md).'
    exit 1
}

$port = (Select-String -Path '.env' -Pattern '^HTTP_PORT=(\d+)').Matches.Groups[1].Value
if (-not $port) { $port = '80' }

Write-Output 'Запускаю приложение в Docker...'
if ($Build) { docker compose up -d --build --wait } else { docker compose up -d --wait }
if ($LASTEXITCODE -ne 0) { Write-Output 'Docker не запустился. Откройте Docker Desktop и повторите.'; exit 1 }

Write-Output ''
Write-Output "Приложение работает на http://localhost:$port. Открываю туннель ($Via)..."
Write-Output ''

if ($Via -eq 'ssh') {
    # localhost.run: без регистрации и установки, адрес https://....lhr.life печатается ниже
    Write-Output 'Ищите строку с адресом https://....lhr.life и откройте его на телефоне.'
    Write-Output ''
    ssh -o StrictHostKeyChecking=accept-new -o ServerAliveInterval=30 -o ExitOnForwardFailure=yes `
        -R "80:127.0.0.1:$port" nokey@localhost.run
} else {
    if (-not (Get-Command cloudflared -ErrorAction SilentlyContinue)) {
        Write-Output 'Не найден cloudflared. Установите: winget install Cloudflare.cloudflared'
        exit 1
    }
    Write-Output 'Ищите строку с адресом https://....trycloudflare.com и откройте его на телефоне.'
    Write-Output ''
    # http2 вместо QUIC: многие сети блокируют UDP, через который работает QUIC
    $cfArgs = @('tunnel', '--no-autoupdate', '--protocol', 'http2', '--url', "http://localhost:$port")
    # VPN в режиме TUN (например, Happ) уводит туннель через свой сервер, и тот рвётся (ошибка 1033).
    # Тогда привязываем cloudflared к адресу настоящего сетевого адаптера: его трафик идёт мимо VPN.
    $tun = Get-NetAdapter | Where-Object { $_.Status -eq 'Up' -and $_.Name -match 'tun' }
    if ($tun) {
        $direct = Get-NetIPConfiguration |
            Where-Object { $_.IPv4DefaultGateway -and $_.NetAdapter.HardwareInterface } |
            Select-Object -First 1
        if ($direct) {
            $ip = @($direct.IPv4Address)[0].IPAddress
            Write-Output "Включён VPN ($($tun.Name)): туннель пойдёт напрямую через $($direct.InterfaceAlias) ($ip)."
            $cfArgs += @('--edge-bind-address', $ip)
        }
    }
    cloudflared @cfArgs
}
