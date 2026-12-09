# Plumbline installer for Windows. Run `.\install.ps1 --help`.
# Keep in step with install.sh: same flags, same --dry-run output, same .env
# (scripts/test_install_parity.py compares them in CI).
# Everything runs inside a function that throws, so `irm ... | iex` never
# closes the terminal with `exit`.

# The release job sets this to the tag the script was published with.
$PlumblineVersion = 'latest'
$Repo = 'AaronProbha18/Plumbline'

function Show-Usage {
    @'
Usage: .\install.ps1 [options]

Installs and starts Plumbline from the published image. Needs Docker with
Compose. Writes ~/.plumbline/.env on the first run only; a re-run upgrades
the image and keeps your settings and documents.

Options:
  --model ID          chat model, e.g. ollama:llama3.1:8b (default: chosen by GPU and RAM)
  --gpu KIND          none, nvidia or apple (default: detected)
  --ram-gb N          RAM in GB (default: detected)
  --ollama WHERE      host or bundled (default: host Ollama if a container can reach it)
  --os NAME           macos, linux or windows (default: detected)
  --no-open           do not open the browser
  --dry-run           print the plan and change nothing
  -h, --help          show this help

Environment:
  PLUMBLINE_BASE_URL  where to fetch compose.install.yml and install-defaults.json
                      (default: this script's release on GitHub)
'@
}

class InstallError : System.Exception {
    [int] $Code
    InstallError([string] $Message, [int] $Code) : base($Message) { $this.Code = $Code }
}
function Stop-Install([string] $Message, [int] $Code = 1) { throw [InstallError]::new($Message, $Code) }

function Test-Command([scriptblock] $Block) {
    $prev = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    try { & $Block *> $null; return ($LASTEXITCODE -eq 0) } catch { return $false } finally { $ErrorActionPreference = $prev }
}

# https for any host; http only for localhost, 127.0.0.1 or [::1]. Parsed, not prefix-matched,
# so http://localhost.evil.com and http://localhost@evil.com fail. Keep in step with install.sh.
function Test-BaseUrl([string] $u) {
    $uri = $null
    if (-not [Uri]::TryCreate($u, [UriKind]::Absolute, [ref] $uri)) { return $false }
    if ($u -cnotmatch '^https?://') { return $false }
    $auth = ($u -replace '^https?://', '') -replace '(?s)[/?#].*$', ''
    if ($auth -eq '' -or $auth -match '[@\\\s]' -or $uri.UserInfo) { return $false }
    if ($auth -cnotmatch '^(\[[^\]]*\]|[^:\[\]]*)(:[0-9]+)?$') { return $false }
    $hostName = $Matches[1]
    if ($hostName -eq '') { return $false }
    if ($u -cmatch '^https://') { return $true }
    return ($hostName -cin 'localhost', '127.0.0.1', '[::1]') -and ($uri.Host -in 'localhost', '127.0.0.1', '[::1]')
}

# Wrapper: strict errors, and the caller's settings and the temp dir restored on every exit.
function Install-Plumbline([string[]] $Arguments) {
    $prevPref = $ErrorActionPreference; $prevTag = $env:PLUMBLINE_TAG
    $script:TempSrc = $null
    $ErrorActionPreference = 'Stop'
    try { Invoke-Install $Arguments }
    finally {
        $ErrorActionPreference = $prevPref
        $env:PLUMBLINE_TAG = $prevTag
        if ($script:TempSrc) { Remove-Item -Recurse -Force $script:TempSrc -ErrorAction SilentlyContinue }
    }
}

function Invoke-Install([string[]] $Arguments) {
    $dry = $false; $open = $true; $model = ''; $gpu = ''; $ram = ''; $ollama = ''; $os = ''
    for ($i = 0; $i -lt $Arguments.Count; $i++) {
        $a = $Arguments[$i]
        switch -CaseSensitive ($a) {
            '--dry-run' { $dry = $true }
            '--no-open' { $open = $false }
            { $_ -cin '-h', '--help' } { Show-Usage; return }
            { $_ -cin '--model', '--gpu', '--ram-gb', '--ollama', '--os' } {
                if ($i + 1 -ge $Arguments.Count) { Stop-Install "Missing value for $a (see --help)" 2 }
                $i++
                switch -CaseSensitive ($a) {
                    '--model' { $model = $Arguments[$i] }
                    '--gpu' { $gpu = $Arguments[$i] }
                    '--ram-gb' { $ram = $Arguments[$i] }
                    '--ollama' { $ollama = $Arguments[$i] }
                    '--os' { $os = $Arguments[$i] }
                }
            }
            default { Stop-Install "Unknown option: $a (see --help)" 2 }
        }
    }
    if ($gpu -cnotin '', 'none', 'nvidia', 'apple') { Stop-Install '--gpu must be none, nvidia or apple' 2 }
    if ($ollama -cnotin '', 'host', 'bundled') { Stop-Install '--ollama must be host or bundled' 2 }
    if ($os -cnotin '', 'macos', 'linux', 'windows') { Stop-Install '--os must be macos, linux or windows' 2 }
    if ($ram -ne '' -and $ram -notmatch '^[0-9]+$') { Stop-Install '--ram-gb must be a whole number' 2 }
    if ($env:PLUMBLINE_BASE_URL -and -not (Test-BaseUrl $env:PLUMBLINE_BASE_URL)) {
        Stop-Install 'PLUMBLINE_BASE_URL must be https://, or http:// only for localhost, 127.0.0.1 or [::1].' 2
    }

    $onWindows = ($PSVersionTable.PSEdition -ne 'Core') -or $IsWindows
    $conf = Join-Path $HOME '.plumbline'

    # --- Docker ---
    function Assert-Docker {
        if (-not (Test-Command { docker version })) {
            Stop-Install 'Docker is not installed or not running. Install and start it: https://docs.docker.com/get-docker/'
        }
        if (-not (Test-Command { docker compose version })) {
            Stop-Install 'Docker Compose v2 is required. See https://docs.docker.com/compose/install/'
        }
    }
    if (-not $dry) { Assert-Docker }

    # --- Defaults file ---
    if ($env:PLUMBLINE_BASE_URL) { $base = $env:PLUMBLINE_BASE_URL }
    elseif ($PlumblineVersion -eq 'latest') { $base = "https://github.com/$Repo/releases/latest/download" }
    else { $base = "https://github.com/$Repo/releases/download/$PlumblineVersion" }
    $src = $PSScriptRoot
    if (-not ($src -and (Test-Path (Join-Path $src 'install-defaults.json')) -and (Test-Path (Join-Path $src 'compose.install.yml')))) {
        $src = Join-Path ([IO.Path]::GetTempPath()) ("plumbline-" + [Guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory -Path $src | Out-Null
        $script:TempSrc = $src
        if ($PSVersionTable.PSEdition -ne 'Core') { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 }
        foreach ($f in 'install-defaults.json', 'compose.install.yml') {
            try { Invoke-WebRequest -UseBasicParsing -Uri "$base/$f" -OutFile (Join-Path $src $f) }
            catch { Stop-Install "Could not download $base/${f}: $($_.Exception.Message)" }
        }
    }
    $defaults = Get-Content -Raw (Join-Path $src 'install-defaults.json') | ConvertFrom-Json
    $minRam = [int] $defaults.min_ram_gb_for_gpu_model
    $embDim = [string] $defaults.embedding_dim

    # --- Detection ---
    if (-not $os) {
        if ($onWindows) { $os = 'windows' } else { Stop-Install 'This script is for Windows. On macOS or Linux, use install.sh.' }
    }
    if (-not $ram) {
        # Rounded to the nearest GB: a "16 GB" laptop reports a little under 16.
        $bytes = (Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory
        $ram = [string] [math]::Floor(($bytes + 512MB) / 1GB)
    }
    if (-not $gpu) {
        $gpu = 'none'
        if ($os -ne 'macos' -and (Test-Command { nvidia-smi -L })) { $gpu = 'nvidia' }
    }

    $hostUrl = 'http://host.docker.internal:11434'
    $bundledUrl = 'http://ollama:11434'
    $envFile = Join-Path $conf '.env'
    $keep = Test-Path $envFile
    if ($keep) {
        # Re-run: provider and models come from the existing config.
        $lines = @(Get-Content $envFile)
        # Every key the compose file needs is a key of the .env template. Never edit the file.
        foreach ($t in $defaults.env_template) {
            $k = $t.Split('=')[0]
            if (-not ($lines | Where-Object { $_ -like "$k=*" })) {
                Stop-Install "Existing ~/.plumbline/.env is missing $k. Add it, or delete the file to start over. Nothing was changed."
            }
        }
        $llm = ($lines | Where-Object { $_ -like 'PLUMBLINE_LLM=*' }) -replace '^PLUMBLINE_LLM=', ''
        $emb = ($lines | Where-Object { $_ -like 'PLUMBLINE_EMBEDDINGS=*' }) -replace '^PLUMBLINE_EMBEDDINGS=', ''
        $url = ($lines | Where-Object { $_ -like 'PLUMBLINE_MODEL_BASE_URL=*' }) -replace '^PLUMBLINE_MODEL_BASE_URL=', ''
        $ollama = if ($url -eq $bundledUrl) { 'bundled' } else { 'host' }
        $ollamaWhy = 'from the existing config'
    }
    else {
        if (-not $ollama) {
            if ($dry) { Assert-Docker }
            $curlImage = ((Get-Content (Join-Path $src 'compose.install.yml')) | Where-Object { $_ -match '^\s*image: curlimages/curl' } | Select-Object -First 1) -replace '^\s*image: (\S+).*', '$1'
            if (Test-Command { docker run --rm --add-host host.docker.internal:host-gateway $curlImage -fsS -m 5 "$hostUrl/api/tags" }) {
                $ollama = 'host'; $ollamaWhy = 'reachable from a container'
            }
            else {
                $onHost = $false
                try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 -Uri 'http://localhost:11434/api/tags' | Out-Null; $onHost = $true } catch {}
                if ($onHost) {
                    if ($os -eq 'macos') { Stop-Install 'Ollama is running but containers cannot reach it. Set OLLAMA_HOST=0.0.0.0, restart Ollama, then run this again.' }
                    $ollama = 'bundled'; $ollamaWhy = 'host Ollama is not reachable from a container (it listens on 127.0.0.1 only)'
                }
                else {
                    if ($os -eq 'macos') { Stop-Install 'Plumbline needs Ollama running natively on a Mac so it can use the GPU: install it from https://ollama.com/download, start it, then run this again.' }
                    $ollama = 'bundled'; $ollamaWhy = 'no Ollama found on this machine'
                }
            }
        }
        else { $ollamaWhy = 'set by --ollama' }
        $url = if ($ollama -eq 'host') { $hostUrl } else { $bundledUrl }
    }

    # A GPU Ollama can use: Apple Silicon only natively, NVIDIA anywhere.
    $usable = ($gpu -eq 'nvidia') -or ($gpu -eq 'apple' -and $ollama -eq 'host')

    if (-not $keep) {
        if ($model) { $llm = $model; $why = 'set by --model' }
        elseif ($usable -and [int] $ram -ge $minRam) { $llm = $defaults.gpu_model; $why = "usable GPU ($gpu) and $ram GB RAM, at least $minRam GB" }
        elseif ($usable) { $llm = $defaults.cpu_model; $why = "$ram GB RAM is below $minRam GB" }
        else { $llm = $defaults.cpu_model; $why = 'no usable GPU found' }
        $emb = $defaults.embedding_model
    }

    $profileName = ''
    if ($ollama -eq 'bundled') { $profileName = if ($gpu -eq 'nvidia') { 'bundled-nvidia' } else { 'bundled' } }

    function Expand-Template([string] $password) {
        $defaults.env_template | ForEach-Object {
            $_.Replace('{llm}', $llm).Replace('{embeddings}', $emb).Replace('{embedding_dim}', $embDim).Replace('{model_base_url}', $url).Replace('{db_password}', $password)
        }
    }

    Write-Output "Detected: os=$os, ram=$ram GB, gpu=$gpu"
    Write-Output "Ollama: $ollama ($ollamaWhy)"
    if ($keep) {
        Write-Output 'Config: keeping existing ~/.plumbline/.env'
        Write-Output "Chat model: $llm"
    }
    else { Write-Output "Chat model: $llm ($why)" }
    Write-Output "Embedding model: $emb (dimension $embDim)"

    if ($dry) {
        Write-Output 'Dry run: nothing will be changed. A real run would:'
        Write-Output '  1. write compose.install.yml to ~/.plumbline/compose.yml'
        if ($keep) { Write-Output '  2. keep ~/.plumbline/.env as it is' }
        else {
            Write-Output '  2. create ~/.plumbline/.env (readable only by you) with:'
            Expand-Template '<generated>' | ForEach-Object { Write-Output "       $_" }
        }
        $shown = if ($profileName) { $profileName } else { 'none' }
        Write-Output "  3. pull the images and models (compose profile: $shown)"
        Write-Output '  4. start Plumbline and wait for http://localhost:8000/health'
        return
    }

    # --- Install ---
    New-Item -ItemType Directory -Force -Path $conf | Out-Null
    if (-not $onWindows) { & chmod 700 $conf }
    Copy-Item (Join-Path $src 'compose.install.yml') (Join-Path $conf 'compose.yml') -Force
    if (-not $keep) {
        $bytes = New-Object byte[] 48
        [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
        $password = ([Convert]::ToBase64String($bytes) -replace '[^A-Za-z0-9]', '').Substring(0, 32)
        # Create the empty file and lock it to the current user before the password goes in.
        New-Item -ItemType File -Path $envFile | Out-Null
        if ($onWindows) {
            $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
            & icacls $envFile /inheritance:r /grant:r "*${sid}:(R,W)" | Out-Null
            if ($LASTEXITCODE -ne 0) { Remove-Item $envFile; Stop-Install "Could not restrict access to $envFile" }
        }
        else { & chmod 600 $envFile }
        $text = ((Expand-Template $password) -join "`n") + "`n"
        try { [IO.File]::WriteAllText($envFile, $text, (New-Object Text.UTF8Encoding $false)) }
        catch { Remove-Item $envFile -Force -ErrorAction SilentlyContinue; Stop-Install "Could not write ${envFile}: $($_.Exception.Message)" }
    }

    if ($PlumblineVersion -ne 'latest' -and -not $env:PLUMBLINE_TAG) { $env:PLUMBLINE_TAG = $PlumblineVersion.TrimStart('v') }
    $compose = @('compose', '-f', (Join-Path $conf 'compose.yml'))
    if ($profileName) { $compose += @('--profile', $profileName) }

    Write-Output 'Pulling images (this can take a while the first time)...'
    & docker @compose pull
    if ($LASTEXITCODE -ne 0) { Stop-Install 'docker compose pull failed' }
    Write-Output 'Pulling models...'
    & docker @compose run --rm models
    if ($LASTEXITCODE -ne 0) { Stop-Install 'Pulling the models failed' }
    & docker @compose up -d
    if ($LASTEXITCODE -ne 0) { Stop-Install 'docker compose up failed' }

    Write-Output 'Waiting for Plumbline to start...'
    $healthy = $false
    for ($n = 0; $n -lt 60 -and -not $healthy; $n++) {
        try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 -Uri 'http://localhost:8000/health' | Out-Null; $healthy = $true }
        catch { Start-Sleep -Seconds 2 }
    }
    if (-not $healthy) { Stop-Install "Plumbline did not become healthy in 2 minutes. See: docker compose -f `"$(Join-Path $conf 'compose.yml')`" logs app" }
    Write-Output 'Plumbline is running at http://localhost:8000'
    if ($open) { try { Start-Process 'http://localhost:8000' } catch {} }
}

try { Install-Plumbline $args; $code = 0 }
catch [InstallError] { [Console]::Error.WriteLine($_.Exception.Message); $code = $_.Exception.Code }
catch { [Console]::Error.WriteLine($_.Exception.Message); $code = 1 }
# Only a script file may exit; under `irm | iex` that would close the terminal.
if ($PSCommandPath -and $code -ne 0) { exit $code }
