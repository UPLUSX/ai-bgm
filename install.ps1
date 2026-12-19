# ai-bgm one-line installer for Windows (PowerShell 5.1+ / PowerShell 7+)
#
#   One-liner (defaults):
#     irm https://raw.githubusercontent.com/UPLUSX/ai-bgm/main/install.ps1 | iex
#
#   With options, save it first or run from a checkout:
#     powershell -ExecutionPolicy Bypass -File .\install.ps1 [-WithSSO] [-SkipAssets] [-SkipSkill] [-Force]
#
# What it does (idempotent, safe to re-run):
#   1. Copies the skill to ~/.agents/skills/ai-bgm (plus ~/.claude, ~/.workbuddy, ~/.codebuddy when present)
#   2. Saves a repo copy to ~/.ai-bgm/repo
#   3. pip-installs pedalboard / numpy / pretty_midi into ~/.ai-bgm/tools/pylibs
#   4. Downloads FluidSynth 2.6.4 (Windows x64)
#   5. Downloads SoundFonts: GeneralUser GS, FluidR3_GM (+ Sonatina SSO with -WithSSO)
#   6. Downloads Decent Sampler 1.48.0 (no-installer Windows build)
#   7. Checks ffmpeg (tries winget; rendering still works without it, just no loudness normalisation)
#   8. Extracts any Pianobook pack zips found in ~/.ai-bgm/packs into tools/pianobook
#   9. Runs `bgm.py doctor`

param(
    [string]$HomeDir = "",
    [string]$ToolsDir = "",
    [string]$RepoSlug = "UPLUSX/ai-bgm",
    [string]$Branch = "main",
    [switch]$WithSSO,
    [switch]$SkipAssets,
    [switch]$SkipSkill,
    [switch]$Force,
    [string]$IndexUrl = ""
)

# NOTE: keep EAP=Continue: PowerShell 5.1 turns any native stderr output (pip, winget, python fetch)
# into a terminating error when EAP=Stop.  We check $LASTEXITCODE / Test-Path explicitly instead.
$ErrorActionPreference = "Continue"
$ProgressPreference = "SilentlyContinue"

if (-not $HomeDir) { $HomeDir = Join-Path $env:USERPROFILE ".ai-bgm" }
$HomeDir = [Environment]::ExpandEnvironmentVariables($HomeDir)
if (-not $ToolsDir) { $ToolsDir = Join-Path $HomeDir "tools" }
$ToolsDir = [Environment]::ExpandEnvironmentVariables($ToolsDir)
$PacksDir = Join-Path $HomeDir "packs"

function Say([string]$m) { Write-Host ("[ai-bgm] " + $m) }

function Get-SystemProxy {
    $p = $env:HTTPS_PROXY
    if (-not $p) { $p = $env:https_proxy }
    if (-not $p) { $p = $env:HTTP_PROXY }
    if (-not $p) { $p = $env:http_proxy }
    if ($p) { if ($p -notmatch '^https?://') { $p = 'http://' + $p }; return $p }
    try {
        $ie = Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings' -ErrorAction Stop
        if ($ie.ProxyEnable -eq 1 -and $ie.ProxyServer) {
            $s = [string]$ie.ProxyServer
            $first = ($s -split ';')[0]
            if ($first -match '=') { $first = ($first -split '=')[-1] }
            if ($first) { if ($first -notmatch '^https?://') { $first = 'http://' + $first }; return $first }
        }
    } catch { }
    return ""
}

$Proxy = Get-SystemProxy
if ($Proxy) { Say ("using proxy: " + $Proxy) }

$script:FetchPy = ""

function Ensure-FetchPy {
    if ($script:FetchPy -and (Test-Path $script:FetchPy)) { return $script:FetchPy }
    $p = Join-Path $env:TEMP ("ai-bgm-fetch-" + [guid]::NewGuid().ToString("N").Substring(0, 8) + ".py")
    $code = @'
import sys, os, ssl, time, urllib.request
url, dest = sys.argv[1], sys.argv[2]
proxy = sys.argv[3] if len(sys.argv) > 3 else ""
if proxy.lower() in ("", "none", "-"):
    proxy = ""
ctx = ssl._create_unverified_context()
handlers = [urllib.request.HTTPSHandler(context=ctx)]
if proxy:
    handlers.insert(0, urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
op = urllib.request.build_opener(*handlers)
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ai-bgm-installer"})
tmp = dest + ".part"
last = None
for attempt in range(4):
    try:
        with op.open(req, timeout=180) as r, open(tmp, "wb") as f:
            while True:
                b = r.read(262144)
                if not b:
                    break
                f.write(b)
        os.replace(tmp, dest)
        print("OK %d" % os.path.getsize(dest))
        sys.exit(0)
    except Exception as e:
        last = e
        time.sleep(1.5)
print("FAIL %r" % (last,))
sys.exit(1)
'@
    Set-Content -Path $p -Value $code -Encoding ASCII
    $script:FetchPy = $p
    return $p
}

function Get-File([string]$Url, [string]$Dest, [int64]$MinSize = 1) {
    if ((Test-Path $Dest) -and (-not $Force)) {
        $len = (Get-Item $Dest).Length
        if ($len -ge $MinSize) {
            Say ("exists, skip: " + (Split-Path $Dest -Leaf) + " (" + [math]::Round($len / 1MB, 1) + " MB)")
            return $true
        }
    }
    $dir = Split-Path $Dest -Parent
    if ($dir -and -not (Test-Path $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
    if (Test-Path $Dest) { Remove-Item -Force $Dest -ErrorAction SilentlyContinue }
    $fetch = Ensure-FetchPy
    $proxyArg = "none"
    if ($Proxy) { $proxyArg = $Proxy }
    Say ("downloading: " + (Split-Path $Dest -Leaf) + "  <-  " + $Url)
    $out = & python $fetch $Url $Dest $proxyArg 2>&1
    $rc = $LASTEXITCODE
    if ($rc -ne 0) {
        Say ("download FAILED: " + $Url)
        Say (($out | Out-String).Trim())
        return $false
    }
    $len = (Get-Item $Dest).Length
    Say ("  got " + [math]::Round($len / 1MB, 1) + " MB")
    return $true
}

function Expand-ZipFile([string]$Zip, [string]$Dest) {
    if (-not (Test-Path $Zip)) { return $false }
    if (-not (Test-Path $Dest)) { New-Item -ItemType Directory -Force -Path $Dest | Out-Null }
    Expand-Archive -Path $Zip -DestinationPath $Dest -Force
    return $true
}

function Install-SkillCopy([string]$Src, [string]$Dst) {
    $parent = Split-Path $Dst -Parent
    if (-not (Test-Path $parent)) { New-Item -ItemType Directory -Force -Path $parent | Out-Null }
    if (Test-Path $Dst) { Remove-Item -Recurse -Force $Dst }
    New-Item -ItemType Directory -Force -Path $Dst | Out-Null
    foreach ($it in @("SKILL.md", "scripts", "examples", "references", "docs")) {
        $p = Join-Path $Src $it
        if (Test-Path $p) { Copy-Item -Recurse -Force -Path $p -Destination $Dst }
    }
}

# ---------------------------------------------------------------------------
# 1. Locate source (existing checkout or download the repo zip)
# ---------------------------------------------------------------------------
$src = $null
if ($PSScriptRoot) {
    $cand = Join-Path $PSScriptRoot "SKILL.md"
    if (Test-Path $cand) { $src = $PSScriptRoot }
}
if (-not $src) {
    Say "downloading repository zip from GitHub ..."
    $zip = Join-Path $env:TEMP "ai-bgm-src.zip"
    if (Test-Path $zip) { Remove-Item -Force $zip -ErrorAction SilentlyContinue }
    $url = "https://codeload.github.com/$RepoSlug/zip/refs/heads/$Branch"
    if (-not (Get-File $url $zip 1000)) {
        throw "Could not download the repository. Check your network / proxy, or clone the repo manually and run install.ps1 from inside it."
    }
    $ext = Join-Path $env:TEMP ("ai-bgm-src-" + [guid]::NewGuid().ToString("N").Substring(0, 8))
    Expand-ZipFile $zip $ext | Out-Null
    $d = Get-ChildItem $ext -Directory | Select-Object -First 1
    if (-not $d) { throw "unexpected repo zip layout" }
    $src = $d.FullName
}
Say ("source: " + $src)

# ---------------------------------------------------------------------------
# 2. Directories + repo copy at ~/.ai-bgm/repo
# ---------------------------------------------------------------------------
New-Item -ItemType Directory -Force -Path $HomeDir | Out-Null
New-Item -ItemType Directory -Force -Path $ToolsDir | Out-Null
New-Item -ItemType Directory -Force -Path $PacksDir | Out-Null

$repoDst = Join-Path $HomeDir "repo"
$srcNorm = [System.IO.Path]::GetFullPath($src).TrimEnd('\')
$dstNorm = [System.IO.Path]::GetFullPath($repoDst).TrimEnd('\')
if ($srcNorm -ne $dstNorm) {
    if (Test-Path $repoDst) { Remove-Item -Recurse -Force $repoDst }
    New-Item -ItemType Directory -Force -Path $repoDst | Out-Null
    $items = Get-ChildItem -Path $src -Force | Where-Object { $_.Name -notin @(".git", ".tools", "outputs", "__pycache__") }
    foreach ($it in $items) { Copy-Item -Recurse -Force -Path $it.FullName -Destination $repoDst }
    Say ("repo copy -> " + $repoDst)
}

# ---------------------------------------------------------------------------
# 3. Install skill into agent skill directories
# ---------------------------------------------------------------------------
if (-not $SkipSkill) {
    $skillRoots = @(Join-Path $env:USERPROFILE ".agents\skills\ai-bgm")
    foreach ($agentDir in @(".claude", ".workbuddy", ".codebuddy")) {
        $base = Join-Path $env:USERPROFILE $agentDir
        if (Test-Path $base) { $skillRoots += (Join-Path $base "skills\ai-bgm") }
    }
    foreach ($dst in $skillRoots) {
        Install-SkillCopy $src $dst
        Say ("skill installed -> " + $dst)
    }
}

$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) {
    Say "WARNING: Python was not found on PATH. Install Python 3.10+ (e.g. from python.org) and re-run this installer."
}

# ---------------------------------------------------------------------------
# 4. Assets
# ---------------------------------------------------------------------------
if (-not $SkipAssets) {
    $libs = Join-Path $ToolsDir "pylibs"

    if ($py) {
        New-Item -ItemType Directory -Force -Path $libs | Out-Null
        $probe = $null
        try { $probe = & python -c "import sys; sys.path.insert(0, r'$libs'); import numpy, pedalboard, pretty_midi; print('OK')" 2>$null } catch { }
        if (($probe -ne "OK") -or $Force) {
            Say "installing Python packages into $libs (pedalboard, numpy, pretty_midi) ..."
            $pipArgs = @("-m", "pip", "install", "--target", $libs, "--upgrade", "pedalboard", "numpy", "pretty_midi", "--timeout", "60", "--progress-bar", "off")
            if ($IndexUrl) { $pipArgs += @("-i", $IndexUrl) }
            & python @pipArgs
            if ($LASTEXITCODE -ne 0) {
                Say "pip install failed. Retry with a mirror, e.g.:  .\install.ps1 -IndexUrl https://pypi.tuna.tsinghua.edu.cn/simple"
            } else {
                Say "python packages installed"
            }
        } else {
            Say "python packages already present ($libs)"
        }
    }

    # --- ffmpeg (optional but recommended) ---
    if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
        Say "ffmpeg not found; trying winget install Gyan.FFmpeg ..."
        $wg = Get-Command winget -ErrorAction SilentlyContinue
        if ($wg) {
            try {
                & winget install --id Gyan.FFmpeg -e --silent --accept-package-agreements --accept-source-agreements 2>&1 | Out-Null
            } catch { }
        }
        if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
            Say "ffmpeg is still missing. Rendering works, but loudness normalisation is skipped."
            Say "  install later: winget install Gyan.FFmpeg   (or https://ffmpeg.org)"
        }
    } else {
        Say ("ffmpeg: " + (Get-Command ffmpeg).Source)
    }

    # --- FluidSynth ---
    $fluidExe = Join-Path $ToolsDir "fluidsynth\fluidsynth-v2.6.4-win10-x64-cpp11\bin\fluidsynth.exe"
    if (-not (Test-Path $fluidExe)) {
        $zip = Join-Path $env:TEMP "ai-bgm-fluidsynth-2.6.4.zip"
        $u = "https://github.com/FluidSynth/fluidsynth/releases/download/v2.6.4/fluidsynth-v2.6.4-win10-x64-cpp11.zip"
        if (Get-File $u $zip 1000000) {
            $sha = (Get-FileHash -Path $zip -Algorithm SHA256).Hash.ToLower()
            $want = "c61d0a5df1228b67efed6d7265ca51075153f6d7edb5d38bbb5fc4b806282ac4"
            if ($sha -ne $want) {
                Say ("WARNING: FluidSynth sha256 mismatch! expected $want got $sha -- not extracting")
            } else {
                Expand-ZipFile $zip (Join-Path $ToolsDir "fluidsynth") | Out-Null
                Say "FluidSynth installed"
            }
        }
    } else { Say "FluidSynth already present" }

    # --- SoundFonts ---
    $sfDir = Join-Path $ToolsDir "soundfonts"
    New-Item -ItemType Directory -Force -Path $sfDir | Out-Null
    $sfJobs = @(
        @{ Url = "https://raw.githubusercontent.com/mrbumpy409/GeneralUser-GS/main/GeneralUser-GS.sf2"; Dest = (Join-Path $sfDir "GeneralUser-GS.sf2"); Min = 32000000 },
        @{ Url = "https://github.com/pianobooster/fluid-soundfont/releases/download/v3.1/FluidR3_GM.sf2"; Dest = (Join-Path $sfDir "FluidR3_GM.sf2"); Min = 148000000 }
    )
    foreach ($j in $sfJobs) { Get-File $j.Url $j.Dest $j.Min | Out-Null }
    if ($WithSSO) {
        $ssoPath = Join-Path $sfDir "Sonatina_Symphonic_Orchestra.sf2"
        if (-not (Test-Path $ssoPath)) {
            $zip = Join-Path $env:TEMP "ai-bgm-sso.zip"
            $u = "https://ftp.osuosl.org/pub/musescore/soundfont/Sonatina_Symphonic_Orchestra_SF2.zip"
            if (Get-File $u $zip 400000000) {
                Expand-ZipFile $zip $sfDir | Out-Null
                Say "Sonatina Symphonic Orchestra installed"
            }
        }
    }

    # --- Decent Sampler ---
    $vst = Join-Path $ToolsDir "decent-sampler\DecentSampler\64-bit\VST3\DecentSampler.vst3\Contents\x86_64-win\DecentSampler.vst3"
    if (-not (Test-Path $vst)) {
        $zip = Join-Path $env:TEMP "ai-bgm-Decent_Sampler-1.48.0-Windows-No-Installer.zip"
        $u = "https://cdn.decentsamples.com/production/builds/ds/1.48.0/Decent_Sampler-1.48.0-Windows-No-Installer.zip"
        if (Get-File $u $zip 100000000) {
            Expand-ZipFile $zip (Join-Path $ToolsDir "decent-sampler") | Out-Null
            if (Test-Path $vst) { Say "Decent Sampler installed" } else { Say "WARNING: Decent Sampler extracted but VST3 path not found: $vst" }
        }
    } else { Say "Decent Sampler already present" }
}

# ---------------------------------------------------------------------------
# 5. Pianobook packs (manual download; auto-extract zips from $PacksDir)
# ---------------------------------------------------------------------------
$pbRoot = Join-Path $ToolsDir "pianobook"
$packJobs = @(
    @{ Match = "*Felt*Fog*"; Dst = (Join-Path $pbRoot "FeltFog"); Check = (Join-Path $pbRoot "FeltFog\Felt & Fog [Free].dsbundle\Hoffmann Felted FREE.dspreset") },
    @{ Match = "*SoftStringSpurs*"; Dst = (Join-Path $pbRoot "SoftStringSpurs"); Check = (Join-Path $pbRoot "SoftStringSpurs\Soft String Spurs (DS)\SSS Core.dspreset") },
    @{ Match = "*SoloCelloSpurs*"; Dst = (Join-Path $pbRoot "SoloCelloSpurs"); Check = (Join-Path $pbRoot "SoloCelloSpurs\DK Solo Cello  (DS)\DK Solo Cello Spurs.dspreset") },
    @{ Match = "*Dusty*Wave*"; Dst = (Join-Path $pbRoot "DustyWave"); Check = (Join-Path $pbRoot "DustyWave\dslib_x\Dusty Wave v1.1.1 - Decent Sampler\04_Explorer (Pad).dspreset") }
)
$packsPresent = Get-ChildItem -Path $PacksDir -Filter *.zip -ErrorAction SilentlyContinue
foreach ($job in $packJobs) {
    # NOTE: -LiteralPath: preset paths contain "[Free]" which Test-Path would treat as a wildcard
    if (Test-Path -LiteralPath $job.Check) { continue }
    $z = $null
    if ($packsPresent) { $z = $packsPresent | Where-Object { $_.Name -like $job.Match } | Select-Object -First 1 }
    if (-not $z) { continue }
    Say ("installing Pianobook pack: " + $z.Name)
    try {
        if ($job.Dst -match "DustyWave") {
            Expand-ZipFile $z.FullName $job.Dst | Out-Null
            $dslib = Get-ChildItem -Path $job.Dst -Recurse -Filter *.dslibrary -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($dslib) {
                $tmpzip = Join-Path $env:TEMP "ai-bgm-dslibrary.zip"
                Copy-Item -Force $dslib.FullName $tmpzip
                Expand-ZipFile $tmpzip (Join-Path $job.Dst "dslib_x") | Out-Null
                Remove-Item -Force $tmpzip -ErrorAction SilentlyContinue
            }
        } else {
            Expand-ZipFile $z.FullName $job.Dst | Out-Null
        }
        if (Test-Path -LiteralPath $job.Check) { Say "  pack OK" } else { Say ("  WARNING: pack extracted but expected preset not found: " + $job.Check) }
    } catch {
        Say ("  pack extract failed: " + $_.Exception.Message)
    }
}

$missingPacks = @()
foreach ($job in $packJobs) { if (-not (Test-Path -LiteralPath $job.Check)) { $missingPacks += $job } }

# ---------------------------------------------------------------------------
# 6. Summary + doctor
# ---------------------------------------------------------------------------
if ($missingPacks.Count -gt 0) {
    Say "Pianobook packs not installed yet (optional, but they are the best-sounding engines):"
    Say "  1) sign up free at https://www.pianobook.co.uk/ and download the Decent Sampler zips for:"
    Say "       Felt & Fog            https://www.pianobook.co.uk/packs/felt-fog/"
    Say "       Soft String Spurs     https://www.pianobook.co.uk/packs/soft-string-spurs/"
    Say "       Solo Cello Spurs      https://www.pianobook.co.uk/packs/solo-cello-spurs/"
    Say "       Dusty Wave            https://www.pianobook.co.uk/packs/dusty-wave/"
    Say "  2) put the 4 downloaded zips into:  $PacksDir"
    Say "  3) re-run this installer (or the one-liner) and they will be extracted automatically"
}

# Prefer the freshly obtained repo's bgm.py so the doctor check reflects the real tools dir
# (also when -SkipSkill is used and the installed skill may be older).
$skillScript = Join-Path $src "scripts\bgm.py"
if (-not (Test-Path -LiteralPath $skillScript)) {
    $skillScript = Join-Path $env:USERPROFILE ".agents\skills\ai-bgm\scripts\bgm.py"
}
if ((Test-Path -LiteralPath $skillScript) -and $py) {
    $env:PYTHONIOENCODING = "utf-8"
    # make the child doctor inspect the directories this run actually installed into (-HomeDir / -ToolsDir aware)
    $env:AI_BGM_HOME = $HomeDir
    $env:AI_BGM_TOOLS = $ToolsDir
    Say "--- bgm.py doctor ---"
    & python $skillScript doctor

    # shown paths: the installed skill (what the agent will call), falling back to the fresh source
    $shownSkill = Join-Path $env:USERPROFILE ".agents\skills\ai-bgm"
    if (-not (Test-Path -LiteralPath $shownSkill)) { $shownSkill = $src }
    $shownScript = Join-Path $shownSkill "scripts\bgm.py"
    $shownExample = Join-Path $shownSkill "examples\sf2-fluidr3-pop.json"
    Say "--- how to try ---"
    Say ('$env:PYTHONIOENCODING="utf-8"')
    Say ('python "' + $shownScript + '" render "' + $shownExample + '"')
    Say "Then ask your AI agent (DSH / Codex / Claude ...):  use the ai-bgm skill to make me a 30s BGM"
}
Say "Done."
