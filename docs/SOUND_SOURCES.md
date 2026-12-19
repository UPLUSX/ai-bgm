# 音源下载与安装详解（SOUND_SOURCES）

> 面向：想**手动安装**、想知道 `install.ps1` 到底装了什么、或者安装卡住要排障的人。
> 一句话结论：**两套引擎、六类资产、约 1.5–2 GB 磁盘**；其中只有 **Pianobook 的 4 个包**需要注册登录手动下载，其余全部可自动 / 直接下载。

---

## 0. 全貌

### 0.1 ai-bgm 用到哪些东西

| # | 名称 | 作用 | 大小 | 来源 | 许可 | 自动安装？ |
|---|---|---|---|---|---|---|
| 1 | Python 3.10+ 及 pip 包（`pedalboard` `numpy` `pretty_midi`） | 运行 `bgm.py`、托管 VST3、写 MIDI | ~60–100 MB | python.org / PyPI | 各自开源（MIT/BSD 等） | ✅ 脚本自动 |
| 2 | **ffmpeg** | 响度归一化（loudnorm）、质检（ebur128） | ~100 MB | winget / ffmpeg.org | LGPL/GPL | ⚠️ 尝试 winget；可不装（会跳过归一化） |
| 3 | **FluidSynth 2.6.4** | 渲染 SF2 的合成器（引擎 B） | 2.6 MB zip | GitHub `FluidSynth/fluidsynth` | LGPL-2.1 | ✅ 脚本自动 |
| 4 | **GeneralUser GS 2.0.3** | 通用 GM SoundFont（引擎 B 音源） | 30.8 MB | GitHub `mrbumpy409/GeneralUser-GS` | 作者许可：个人/商用均可 | ✅ 脚本自动 |
| 5 | **FluidR3_GM** | 通用 GM SoundFont，更饱满（引擎 B 音源） | 141.5 MB | GitHub `pianobooster/fluid-soundfont` | MIT | ✅ 脚本自动 |
| 6 | **Sonatina Symphonic Orchestra** | 交响管弦 SoundFont（可选，引擎 B 音源） | 398 MB zip → 471.8 MB sf2 | OSUOSL / MuseScore 镜像 | CC Sampling Plus 1.0 | ⚠️ `-WithSSO` 自动 / 手动 |
| 7 | **Decent Sampler 1.48.0** | 渲染 `.dspreset` 的免费 VST3 宿主（引擎 A） | 114.7 MB | decent|samples 官方 CDN | 免费软件（免费使用） | ✅ 脚本自动 |
| 8 | **Pianobook 4 个采样库**（Felt & Fog / Soft String Spurs / Solo Cello Spurs / Dusty Wave） | 引擎 A 的真实采样音源：毛毡钢琴 / 中提琴 / 独奏大提琴 / 氛围 pad | 约 1.1 GB | pianobook.co.uk | 各作者（免费下载；商用/署名以各库页面为准） | ❌ **需登录手动下载**；zip 放入 `packs/` 后脚本自动解压 |

> 引擎 A（Pianobook / Decent Sampler）声音质感最好，是「钢琴 / 弦乐 / 大提琴 / pad」BGM 的主力；引擎 B（SF2）装完即可用，适合快速、通用、轻量场景。**只装引擎 B 也能完整跑通（`doctor` 显示 `OK (partial)`）。**

### 0.2 两种安装路线

- **路线 A（推荐，自动）**：跑一行 `install.ps1`（见 §1），自动装好除 Pianobook 外的全部；Pianobook 按 §3.3 手动下 4 个 zip 丢进 `packs/` 再跑一次即可。
- **路线 B（完全手动）**：从 §2 开始一步步做，适合不能跑脚本、想审计、或想装到非默认目录的情况。

### 0.3 最终目录树（默认布局）

```
%USERPROFILE%\.ai-bgm\                    ← 安装根（AI_BGM_HOME）
├─ repo\                                  仓库副本
├─ packs\                                 ★ 手动下载的 Pianobook zip 放这里
└─ tools\                                 ← 所有资产（AI_BGM_TOOLS）
   ├─ pylibs\                             pedalboard / numpy / pretty_midi / mido ...
   ├─ decent-sampler\
   │   └─ DecentSampler\64-bit\VST3\DecentSampler.vst3\Contents\x86_64-win\DecentSampler.vst3
   ├─ fluidsynth\
   │   └─ fluidsynth-v2.6.4-win10-x64-cpp11\bin\fluidsynth.exe
   ├─ soundfonts\
   │   ├─ GeneralUser-GS.sf2
   │   ├─ FluidR3_GM.sf2
   │   └─ Sonatina_Symphonic_Orchestra.sf2        (可选)
   ├─ pianobook\
   │   ├─ FeltFog\Felt & Fog [Free].dsbundle\              (7 个 .dspreset + Samples/)
   │   ├─ SoftStringSpurs\Soft String Spurs (DS)\          (4 个 .dspreset + Samples/)
   │   ├─ SoloCelloSpurs\DK Solo Cello  (DS)\              (1 个 .dspreset + Samples/)
   │   └─ DustyWave\dslib_x\Dusty Wave v1.1.1 - Decent Sampler\  (7 个 .dspreset + Samples/)
   └─ tmp\                                渲染临时文件

%USERPROFILE%\.agents\skills\ai-bgm\      ← skill 本体（DSH / Codex 自动发现）
%USERPROFILE%\.claude\skills\ai-bgm\      ← 若存在 ~/.claude 则安装时也会复制一份
%USERPROFILE%\.workbuddy\skills\ai-bgm\   ← 同上
%USERPROFILE%\.codebuddy\skills\ai-bgm\   ← 同上
```

下文命令里用这两个变量（PowerShell）：

```powershell
$h = "$env:USERPROFILE\.ai-bgm"       # 安装根
$t = "$h\tools"                        # 资产根
```

> 需要自定义位置时：设置环境变量 `AI_BGM_HOME` / `AI_BGM_TOOLS`，或跑 `install.ps1 -HomeDir "D:\ai-bgm"`。

---

## 1. 路线 A：自动安装（先做这个，再按需补 Pianobook）

```powershell
irm https://raw.githubusercontent.com/UPLUSX/ai-bgm/main/install.ps1 | iex
```

或（执行策略受限 / 想加参数时）：

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 [-WithSSO] [-SkipAssets] [-SkipSkill]
```

脚本做的事：① skill 复制到 `~/.agents/skills/ai-bgm`（及已存在的 `.claude/.workbuddy/.codebuddy` skills 目录）→ ② 仓库副本到 `~/.ai-bgm/repo` → ③ pip 装依赖到 `tools/pylibs` → ④ 下载 FluidSynth → ⑤ 下载 GeneralUser GS + FluidR3_GM（`-WithSSO` 再加交响）→ ⑥ 下载 Decent Sampler → ⑦ 检测/尝试装 ffmpeg → ⑧ 解压 `packs/` 里的 Pianobook zip → ⑨ 跑 `doctor`。

**脚本不会替你下载 Pianobook 的 4 个包**（需登录），详见 §3.3。装完直接跳到 §4 验证。

---

## 2. 引擎 B：SF2 音源（FluidSynth + SoundFont）

### 2.1 FluidSynth 2.6.4（Windows x64）

**是什么**：开源的 SoundFont 合成器，命令行 `fluidsynth -ni -F out.wav -r 44100 -g 0.8 <sf2> <midi>` 就能离线把 MIDI 渲染成 WAV。

- 下载地址（官方 GitHub Release，zip 2.6 MB）：
  <https://github.com/FluidSynth/fluidsynth/releases/download/v2.6.4/fluidsynth-v2.6.4-win10-x64-cpp11.zip>
- SHA256：`c61d0a5df1228b67efed6d7265ca51075153f6d7edb5d38bbb5fc4b806282ac4`

**浏览器下载**：点上面链接 → 保存。**命令行下载**（PowerShell；若在代理后面加 `-Proxy http://127.0.0.1:7897`）：

```powershell
Invoke-WebRequest -UseBasicParsing -Uri "https://github.com/FluidSynth/fluidsynth/releases/download/v2.6.4/fluidsynth-v2.6.4-win10-x64-cpp11.zip" -OutFile "$env:TEMP\fluidsynth.zip"
Expand-Archive -Path "$env:TEMP\fluidsynth.zip" -DestinationPath "$t\fluidsynth" -Force
```

**放到哪**：解压到 `$t\fluidsynth\`，最终应有：
`$t\fluidsynth\fluidsynth-v2.6.4-win10-x64-cpp11\bin\fluidsynth.exe`

**校验**：

```powershell
Get-FileHash "$env:TEMP\fluidsynth.zip" -Algorithm SHA256   # 应等于上面的 sha256
Test-Path "$t\fluidsynth\fluidsynth-v2.6.4-win10-x64-cpp11\bin\fluidsynth.exe"   # True
```

> macOS：`brew install fluid-synth`；Debian/Ubuntu：`sudo apt install fluidsynth`。`bgm.py` 会自动在 PATH 里找到 `fluidsynth`。

### 2.2 GeneralUser GS 2.0.3（SF2，30.8 MB）

**是什么**：General MIDI 通用音色库（128 种乐器 + 鼓组），轻快干净；许可明确写到个人/商用均可使用。

- 下载地址：<https://raw.githubusercontent.com/mrbumpy409/GeneralUser-GS/main/GeneralUser-GS.sf2>
- 大小：**32,319,396 字节**
- 放到：`$t\soundfonts\GeneralUser-GS.sf2`（文件名保持原样；下完若浏览器名为 `GeneralUser-GS (1).sf2` 请改回）

```powershell
Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/mrbumpy409/GeneralUser-GS/main/GeneralUser-GS.sf2" -OutFile "$t\soundfonts\GeneralUser-GS.sf2"
```

**校验**：`(Get-Item "$t\soundfonts\GeneralUser-GS.sf2").Length` 应为 `32319396`。
**对应别名**：`sf2/generaluser`

### 2.3 FluidR3_GM（SF2，141.5 MB，MIT）

**是什么**：另一套 GM 通用音色库，比 GeneralUser 更饱满厚实；仓库示例 `sf2-fluidr3-pop.json` 用的就是它。

- 下载地址：<https://github.com/pianobooster/fluid-soundfont/releases/download/v3.1/FluidR3_GM.sf2>
- 大小：**148,398,306 字节**
- SHA256：`74594e8f4250680adf590507a306655a299935343583256f3b722c48a1bc1cb0`
- 放到：`$t\soundfonts\FluidR3_GM.sf2`

```powershell
Invoke-WebRequest -UseBasicParsing -Uri "https://github.com/pianobooster/fluid-soundfont/releases/download/v3.1/FluidR3_GM.sf2" -OutFile "$t\soundfonts\FluidR3_GM.sf2"
Get-FileHash "$t\soundfonts\FluidR3_GM.sf2" -Algorithm SHA256
```

**对应别名**：`sf2/fluidr3`

### 2.4 Sonatina Symphonic Orchestra（可选，471.8 MB sf2）

**是什么**：免费交响管弦采样音源（弦乐、铜管、木管、定音鼓等，SF2 版本）。

- 下载地址（zip **417,656,133 字节**）：
  <https://ftp.osuosl.org/pub/musescore/soundfont/Sonatina_Symphonic_Orchestra_SF2.zip>
- 许可：CC Sampling Plus 1.0
- 解压进 `$t\soundfonts\`，得到 `$t\soundfonts\Sonatina_Symphonic_Orchestra.sf2`（471.8 MB）。

```powershell
Invoke-WebRequest -UseBasicParsing -Uri "https://ftp.osuosl.org/pub/musescore/soundfont/Sonatina_Symphonic_Orchestra_SF2.zip" -OutFile "$env:TEMP\sso.zip"
Expand-Archive -Path "$env:TEMP\sso.zip" -DestinationPath "$t\soundfonts" -Force
Test-Path "$t\soundfonts\Sonatina_Symphonic_Orchestra.sf2"
```

> 用 Python 下载 OSUOSL 时若遇 `SSLCertVerificationError`，可用 `install.ps1 -WithSSO`（脚本用宽松 SSL handler），或直接用浏览器下载。
> **对应别名**：`sf2/sso`

### 2.5 验证 SF2 引擎

```powershell
$bgm = "$env:USERPROFILE\.agents\skills\ai-bgm\scripts\bgm.py"
$env:PYTHONIOENCODING = "utf-8"
python $bgm doctor          # Engine B: FluidSynth OK + SF2 banks ready
python $bgm render "$env:USERPROFILE\.agents\skills\ai-bgm\examples\sf2-fluidr3-pop.json"
```

预期：2–5 秒出片，打印 `I_LUFS ≈ -16`、`TP_dBFS ≤ -1.5`、`duration_s ≈ 23.3`，输出 `outputs\bgm\sf2-fluidr3-pop.wav`。

---

## 3. 引擎 A：Decent Sampler + Pianobook 真实采样库

### 3.1 先理解格式（很重要）

| 格式 | 是什么 | 谁用 |
|---|---|---|
| `.sf2` | SoundFont：单个二进制文件，内嵌采样+映射 | FluidSynth（引擎 B） |
| `.dspreset` | Decent Sampler 预设：**一个 XML 文件** + 同目录下一堆采样 WAV 文件（`Samples/`） | Decent Sampler（引擎 A） |
| `.dslibrary` | Decent Sampler 的**单文件打包格式**（**本质是 zip**），内含若干 `.dspreset` + 采样 | 同上；我们把它当 zip 解出来用 |

所以引擎 A 需要两样东西：**Decent Sampler（播放器/VST3）** + **Pianobook 采样库（预设+采样）**。

### 3.2 下载 Decent Sampler 1.48.0（Windows 免安装版，114.7 MB）

- 下载地址：<https://cdn.decentsamples.com/production/builds/ds/1.48.0/Decent_Sampler-1.48.0-Windows-No-Installer.zip>
  （120,306,635 字节；**CDN 需要浏览器 User-Agent**，用普通浏览器直接点就能下；命令行要加 `-UserAgent`）
- 版本页（其他版本 / macOS / Linux）：<https://store.decentsamples.com/downloads/decent-sampler/versions>

**浏览器下载**：点上面链接 → 保存 zip。
**命令行下载**：

```powershell
Invoke-WebRequest -UseBasicParsing -UserAgent "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36" `
  -Uri "https://cdn.decentsamples.com/production/builds/ds/1.48.0/Decent_Sampler-1.48.0-Windows-No-Installer.zip" `
  -OutFile "$env:TEMP\Decent_Sampler-1.48.0-Windows-No-Installer.zip"
Expand-Archive -Path "$env:TEMP\Decent_Sampler-1.48.0-Windows-No-Installer.zip" -DestinationPath "$t\decent-sampler" -Force
```

**验证关键文件存在**（VST3 在 64-bit 目录里）：

```powershell
Test-Path "$t\decent-sampler\DecentSampler\64-bit\VST3\DecentSampler.vst3\Contents\x86_64-win\DecentSampler.vst3"   # True
```

> 同一 zip 里还有 32-bit 版、独立 App、VST2 等；渲染只用 64-bit VST3 那一个文件。
> macOS / Linux：在版本页选对应包解压到 `$t\decent-sampler\`；`bgm.py` 会按平台探测，但**只在 Windows 实测过**。

### 3.3 下载 4 个 Pianobook 库（唯一需要登录的一步）

**为什么不能自动**：pianobook.co.uk 的下载按钮要登录（免费注册），脚本拿不到你的账号。

**操作（每个库 30 秒）**：

1. 打开 <https://www.pianobook.co.uk/> 注册 / 登录（免费）。
2. **不要**在 Sample Packs 列表页里逛（几千个库会看花）；直接点下面的库页面链接。
3. 在页面**最底部找到「Downloads」区块**，点击下载。
   - 如果显示 **「Log in to download」** → 说明没登录成功，先登录。
   - **选 Decent Sampler 版本**（文件名通常会带 `DecentSampler` 或页面提示 Decent Sampler Free version）。**不要下 Kontakt 版**（需要付费的 Kontakt 播放器，我们用不了）。
4. 把下载的 4 个 zip **原样**放进 `$h\packs\`（脚本按文件名通配符匹配：`*Felt*Fog*`、`*SoftStringSpurs*`、`*SoloCelloSpurs*`、`*Dusty*Wave*`；带 `(1)` 后缀也能匹配）。
5. 重新跑一次安装命令：
   ```powershell
   irm https://raw.githubusercontent.com/UPLUSX/ai-bgm/main/install.ps1 | iex
   ```
   或本地：`powershell -ExecutionPolicy Bypass -File .\install.ps1 -SkipSkill -SkipAssets`
   脚本会把 4 个 zip 解压到正确位置（Dusty Wave 会自动做第二层解包）。

#### 四个库一览

| 库 | 页面 | 下载文件（约） | 大小 | 解压目标目录 | 解压后应有 | 预设数 |
|---|---|---|---|---|---|---|
| **Felt & Fog** | <https://www.pianobook.co.uk/packs/felt-fog/> | `Felt_&_Fog_Free_Edition.zip` | 218 MB | `$t\pianobook\FeltFog\` | `FeltFog\Felt & Fog [Free].dsbundle\Hoffmann Felted FREE.dspreset` | 7 |
| **Soft String Spurs** | <https://www.pianobook.co.uk/packs/soft-string-spurs/> | `885_v3_SoftStringSpurs_DanKeen_DecentSampler.zip` | 475 MB | `$t\pianobook\SoftStringSpurs\` | `SoftStringSpurs\Soft String Spurs (DS)\SSS Core.dspreset` | 4 |
| **Solo Cello Spurs** | <https://www.pianobook.co.uk/packs/solo-cello-spurs/> | `684490_SoloCelloSpurs_DanKeen_DecentSampler.zip` | 274 MB | `$t\pianobook\SoloCelloSpurs\` | `SoloCelloSpurs\DK Solo Cello  (DS)\DK Solo Cello Spurs.dspreset`（注意 `Cello` 后是**两个空格**） | 1 |
| **Dusty Wave** | <https://www.pianobook.co.uk/packs/dusty-wave/> | `Dusty Wave v1.1.1 - Decent Sampler.zip` | 38 MB | `$t\pianobook\DustyWave\` | 需**二次解包** → `DustyWave\dslib_x\Dusty Wave v1.1.1 - Decent Sampler\04_Explorer (Pad).dspreset` | 7 |

#### 如果不想用安装脚本自动解压（手动解压命令）

```powershell
# 1) Felt & Fog
Expand-Archive -LiteralPath "$h\packs\Felt_&_Fog_Free_Edition.zip" -DestinationPath "$t\pianobook\FeltFog" -Force
# 2) Soft String Spurs
Expand-Archive -LiteralPath "$h\packs\885_v3_SoftStringSpurs_DanKeen_DecentSampler.zip" -DestinationPath "$t\pianobook\SoftStringSpurs" -Force
# 3) Solo Cello Spurs
Expand-Archive -LiteralPath "$h\packs\684490_SoloCelloSpurs_DanKeen_DecentSampler.zip" -DestinationPath "$t\pianobook\SoloCelloSpurs" -Force
# 4) Dusty Wave：外层 zip 解完后里面是 .dslibrary（本质是 zip，需再解一次）
Expand-Archive -LiteralPath "$h\packs\Dusty Wave v1.1.1 - Decent Sampler.zip" -DestinationPath "$t\pianobook\DustyWave" -Force
$lib = Get-ChildItem "$t\pianobook\DustyWave" -Recurse -Filter *.dslibrary | Select-Object -First 1
Copy-Item -LiteralPath $lib.FullName "$env:TEMP\DustyWave.zip" -Force
Expand-Archive -LiteralPath "$env:TEMP\DustyWave.zip" -DestinationPath "$t\pianobook\DustyWave\dslib_x" -Force
```

> `Expand-Archive` 不认 `.dslibrary` 扩展名（会报"不是支持的存档文件格式"）——所以要先复制成 `.zip` 再解（等价于 `python -c "import zipfile; zipfile.ZipFile(r'xxx.dslibrary').extractall(r'目标')"`）。

#### 解压后的样子（核对用）

```
$t\pianobook\FeltFog\Felt & Fog [Free].dsbundle\
    ├─ Hoffmann Felted FREE.dspreset  (以及其余 6 个 .dspreset)
    ├─ Samples\   (采样 WAV，245.8 MB)
    ├─ images\ iR\ ...（界面图与内置卷积混响脉冲）
$t\pianobook\SoftStringSpurs\Soft String Spurs (DS)\
    ├─ SSS Core.dspreset / SSS Harmonics.dspreset / SSS Swells.dspreset / SSS Swells Multi.dspreset
    └─ Samples\ (511 MB)
$t\pianobook\SoloCelloSpurs\DK Solo Cello  (DS)\
    ├─ DK Solo Cello Spurs.dspreset
    └─ Samples\ (296 MB)
$t\pianobook\DustyWave\dslib_x\Dusty Wave v1.1.1 - Decent Sampler\
    ├─ 01_Strange Fruit (Pad).dspreset … 07_Platform (Keys).dspreset
    ├─ Samples\ + Images\
```

### 3.4 验证引擎 A

```powershell
$bgm = "$env:USERPROFILE\.agents\skills\ai-bgm\scripts\bgm.py"
$env:PYTHONIOENCODING = "utf-8"
python $bgm doctor
# 应看到: presets ready: 19 / 19 ; Decent Sampler VST3 OK
python $bgm render "$env:USERPROFILE\.agents\skills\ai-bgm\examples\dusty-04-explorer.json"
# 约 47 秒 → 打印 I_LUFS ≈ -16.0, duration_s ≈ 31.0
```

`doctor` 里 `presets ready: N / 19` 会告诉你缺哪组（按 `feltfog` / `softstrings` / `cello` / `dusty` 分组）。

---

## 4. 手动安装 skill 本体（不走 install.ps1 时）

`bgm.py` 在 skill 目录的 `scripts\` 里，所以先要有 skill：

```powershell
# 方式 1：git（需要已装 git）
git clone https://github.com/UPLUSX/ai-bgm "$env:TEMP\ai-bgm"
$dst = "$env:USERPROFILE\.agents\skills\ai-bgm"
New-Item -ItemType Directory -Force -Path $dst | Out-Null
foreach ($it in @("SKILL.md", "scripts", "examples", "references", "docs")) {
    Copy-Item -Recurse -Force -Path "$env:TEMP\ai-bgm\$it" -Destination $dst
}

# 方式 2：浏览器打开 https://github.com/UPLUSX/ai-bgm → Code → Download ZIP → 解压后同上复制
```

- **DSH / Codex**：`~/.agents/skills/ai-bgm/SKILL.md` 是它们都认的 USER 级 skills 位置，放好即被发现。
- **Claude Code**：复制到 `~/.claude/skills/ai-bgm/`（或直接让 agent 读 `~/.agents/skills/ai-bgm/SKILL.md`）。
- **WorkBuddy / CodeBuddy**：复制到 `~/.workbuddy/skills/ai-bgm/` 或 `~/.codebuddy/skills/ai-bgm/`。
- 没有 `git` 也可以直接下载仓库 zip：<https://github.com/UPLUSX/ai-bgm/archive/refs/heads/main.zip>。

---

## 5. 安装速查表（全部资产清单）

| 资产 | 下载 URL | 期望大小 | SHA256（有则校验） | 落点 |
|---|---|---|---|---|
| FluidSynth 2.6.4 | `https://github.com/FluidSynth/fluidsynth/releases/download/v2.6.4/fluidsynth-v2.6.4-win10-x64-cpp11.zip` | 2.7 MB | `c61d0a5df1228b67efed6d7265ca51075153f6d7edb5d38bbb5fc4b806282ac4` | `tools\fluidsynth\`（解压） |
| GeneralUser GS 2.0.3 | `https://raw.githubusercontent.com/mrbumpy409/GeneralUser-GS/main/GeneralUser-GS.sf2` | 32,319,396 B | — | `tools\soundfonts\GeneralUser-GS.sf2` |
| FluidR3_GM | `https://github.com/pianobooster/fluid-soundfont/releases/download/v3.1/FluidR3_GM.sf2` | 148,398,306 B | `74594e8f4250680adf590507a306655a299935343583256f3b722c48a1bc1cb0` | `tools\soundfonts\FluidR3_GM.sf2` |
| Sonatina SSO（可选） | `https://ftp.osuosl.org/pub/musescore/soundfont/Sonatina_Symphonic_Orchestra_SF2.zip` | 417,656,133 B | — | `tools\soundfonts\`（解压出 .sf2） |
| Decent Sampler 1.48.0 | `https://cdn.decentsamples.com/production/builds/ds/1.48.0/Decent_Sampler-1.48.0-Windows-No-Installer.zip` | 120,306,635 B | — | `tools\decent-sampler\`（解压） |
| Felt & Fog | 见 §3.3 页面（需登录） | ~218 MB | — | `packs\` → 自动到 `tools\pianobook\FeltFog\` |
| Soft String Spurs | 见 §3.3 页面（需登录） | ~475 MB | — | `packs\` → `tools\pianobook\SoftStringSpurs\` |
| Solo Cello Spurs | 见 §3.3 页面（需登录） | ~274 MB | — | `packs\` → `tools\pianobook\SoloCelloSpurs\` |
| Dusty Wave | 见 §3.3 页面（需登录） | ~38 MB | — | `packs\` → `tools\pianobook\DustyWave\`（二次解包） |

Python 包：`python -m pip install --target "$t\pylibs" --upgrade pedalboard numpy pretty_midi`
（国内慢可加 `-i https://pypi.tuna.tsinghua.edu.cn/simple`，或 `install.ps1 -IndexUrl ...`）

---

## 6. 常见问题（FAQs）

| 现象 | 原因 | 解决 |
|---|---|---|
| 下载 Decent Sampler 返回 403 | CDN 检查 UA | 浏览器直接点链接；命令行加 `-UserAgent "Mozilla/5.0 ..."`（见 §3.2） |
| `irm` / `Invoke-WebRequest` 连 GitHub 超时 | 网络需代理（本机系统代理可能没开） | 开启代理，或在 PS 里加 `-Proxy http://127.0.0.1:7897`；或先设 `$env:HTTPS_PROXY`；或浏览器下载 zip 手动放好 |
| `git clone/push` 超时 | git 不自动用系统代理 | `git config --global http.proxy http://127.0.0.1:7897`（或 `git -c http.proxy=... clone ...`） |
| Python 下载 OSUOSL 报 SSL 证书错 | 证书链不被 Python 信任 | 用 `install.ps1 -WithSSO` 或浏览器手动下（§2.4） |
| 解压 `.dslibrary` 报「不是支持的存档文件格式」 | `.dslibrary` 扩展名不被 `Expand-Archive` 认 | 复制/改名为 `.zip` 再解（§3.3 代码）；安装脚本已自动处理 |
| hit `irm : 无法连接` | 同上，网络 | 手动下 `install.ps1` 用 `-File` 跑（见 README 可选项） |
| 直接 `.\install.ps1` 报「未数字签名 / 禁止运行脚本」 | PowerShell 执行策略 | `powershell -ExecutionPolicy Bypass -File .\install.ps1`，或用 `irm ... \| iex` |
| `doctor` 显示 `presets ready: 0 / 19` | Pianobook 没装/没解压对 | 看 §3.3，`packs/` 放 zip 后重跑；或手动解压到 §0.3 的目录结构 |
| `doctor` 显示 `OK (partial: only engine B is ready)` | 正常：SF2 装好，Pianobook 还没装 | 只跑 SF2 完全没问题；要钢琴/弦乐就装 Pianobook |
| 提示 `preset file not found: ...\Felt & Fog [Free].dsbundle\...` | 路径层级不对 / 没解压 | 对照 §3.3 解压后树；注意 `[Free]`、`DK Solo Cello  (DS)` 两个空格等原样保留 |
| `pip install` 慢 / 超时 | PyPI 网络 | `-i https://pypi.tuna.tsinghua.edu.cn/simple` 或 `install.ps1 -IndexUrl ...` |
| `ffmpeg` 没装 | — | 渲染可继续但无响度归一化；`winget install --id Gyan.FFmpeg -e` 或 ffmpeg.org |
| 磁盘占用 | 全部资产 ~1.5GB（加 SSO ~2GB） | 装之前留 2GB；删 `packs\` 里的 zip 可省 ~1GB（已解压后） |
| 想重装某个音源 | — | 删对应子目录（如 `tools\soundfonts\FluidR3_GM.sf2`）再重跑安装脚本 |
| 想更新 | — | 重跑一行安装（skill 与 repo 会更新；资产已存在会跳过） |
| 想卸载 | — | 删 `~/.ai-bgm`、`~/.agents/skills/ai-bgm`（及其他 agent 的 skills/ai-bgm 副本）即可 |

---

## 7. 许可与署名（装之前/发行前请看）

| 组件 | 许可 | 备注 |
|---|---|---|
| ai-bgm 代码与文档 | **MIT** | 见仓库 [LICENSE](../LICENSE) |
| FluidSynth | LGPL-2.1 | 仅作为独立命令行程序调用 |
| Decent Sampler | 免费软件（decent\|samples） | 只从官方 CDN 下载，不在本仓库分发 |
| FluidR3_GM | MIT | 作者 Frank Wen；见 pianobooster/fluid-soundfont |
| GeneralUser GS | 作者许可（GeneralUser GS License v2.0） | 允许个人/商业音乐创作使用；见 mrbumpy409/GeneralUser-GS |
| Sonatina Symphonic Orchestra | CC Sampling Plus 1.0 | 需按 CC 要求署名；见 peastman/sso |
| Felt & Fog | 作者 Renger Koning（pianobook） | 免费版；商业/署名以其页面为准 |
| Soft String Spurs / Solo Cello Spurs | 作者 Dan Keen（pianobook） | 同上 |
| Dusty Wave | 作者 roberg（pianobook） | 同上 |
| ffmpeg | LGPL/GPL（视构建） | 仅作为外部命令行工具调用 |

> Pianobook 各库授权由作者在页面标注（部分要求署名或限制商用）；**用前到对应页面确认**。本仓库不附带任何第三方采样/音源文件，均由安装器/你从官方地址下载。

---

## 8. 相关文档

- [README.md](../README.md) — 一分钟上手、用法、原理
- [SKILL.md](../SKILL.md) — Agent 使用说明：预设选择、编曲配方、验收线
- [references/presets.md](../references/presets.md) — 19 个 Pianobook 预设 + 3 个 SF2 的别名/层配置
- [references/setup.md](../references/setup.md) — 安装 / 重装 / 排障精简版
