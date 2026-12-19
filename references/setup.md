# 安装 / 重装指南（ai-bgm）

> 📖 **更详细的逐项说明（每个音源是什么 / 去哪下载 / 放到哪 / 怎么校验 / 排障 FAQ / 许可）见 [docs/SOUND_SOURCES.md](../docs/SOUND_SOURCES.md)。** 本文是精简版。
>
> 本机验证环境：**Windows 11 x64 + Python 3.11**。macOS / Linux 没有实测（见 §4）。
> 安装后的布局都在 `~/.ai-bgm` 下（可用 `AI_BGM_HOME` 改）。

## 1. 一键安装（Windows，推荐）

PowerShell（普通用户权限即可，不需要管理员）：

```powershell
irm https://raw.githubusercontent.com/UPLUSX/ai-bgm/main/install.ps1 | iex
```

> 如果你在国内网络 / 代理后面：脚本会自动读系统代理（注册表 `ProxyServer`）或 `HTTPS_PROXY` 环境变量；
> 若 `irm` 本身下载不动，可先设置好系统代理，或手动下载 `install.ps1` 后运行：`powershell -ExecutionPolicy Bypass -File .\install.ps1`。

脚本会做这些事（可重复运行，幂等）：

| 步骤 | 内容 | 落点 |
|---|---|---|
| 1 | 把 skill 复制到 `~/.agents/skills/ai-bgm/`（DSH 与 Codex 的 USER 级 skills 目录）；若存在 `~/.claude`、`~/.workbuddy`、`~/.codebuddy` 也一并复制 | `~/.agents/skills/ai-bgm` 等 |
| 2 | 把仓库副本保存到 `~/.ai-bgm/repo/`（README/文档/脚本的完整拷贝） | `~/.ai-bgm/repo` |
| 3 | 安装 Python 依赖到 `~/.ai-bgm/tools/pylibs`（pedalboard / numpy / pretty_midi） | `~/.ai-bgm/tools/pylibs` |
| 4 | 下载 **FluidSynth 2.6.4**（Windows x64） | `~/.ai-bgm/tools/fluidsynth/...` |
| 5 | 下载 SoundFont：**GeneralUser GS**、**FluidR3_GM**（`-WithSSO` 额外下 Sonatina 交响 471MB） | `~/.ai-bgm/tools/soundfonts/` |
| 6 | 下载 **Decent Sampler 1.48.0**（免安装 Windows 版） | `~/.ai-bgm/tools/decent-sampler/` |
| 7 | 检测并尝试安装 `ffmpeg`（winget；没有也不阻塞：渲染可用，只是跳过响度归一化） | 系统 PATH |
| 8 | 打印状态；若 `~/.ai-bgm/packs/` 里有 Pianobook zip 会一起解压安装 | `~/.ai-bgm/tools/pianobook/` |

常用参数（不传则用默认值；`irm | iex` 无法传参，需要参数时把脚本存盘用 `-File` 运行；执行策略受限时加 `-ExecutionPolicy Bypass`）：

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 -WithSSO          # 另外下载 Sonatina 交响管弦 SF2（471MB）
powershell -ExecutionPolicy Bypass -File .\install.ps1 -SkipAssets       # 只装/更新 skill，不下载资产
powershell -ExecutionPolicy Bypass -File .\install.ps1 -SkipSkill        # 只安装/下载资产
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Force            # 忽略已存在，强制重新下载
powershell -ExecutionPolicy Bypass -File .\install.ps1 -HomeDir "D:\ai-bgm"   # 改安装根目录
powershell -ExecutionPolicy Bypass -File .\install.ps1 -IndexUrl "https://pypi.tuna.tsinghua.edu.cn/simple"   # pip 换镜像
```

安装完验证：

```powershell
$env:PYTHONIOENCODING='utf-8'
python "$env:USERPROFILE\.agents\skills\ai-bgm\scripts\bgm.py" doctor
python "$env:USERPROFILE\.agents\skills\ai-bgm\scripts\bgm.py" render "$env:USERPROFILE\.agents\skills\ai-bgm\examples\sf2-fluidr3-pop.json"
```

SF2 示例装完即可跑（约 2–5 秒出片）。Pianobook 示例需要先装下 §3 的 4 个库。

## 2. 安装后的目录结构

```
~/.ai-bgm/
├─ repo/                          仓库完整副本（README 等）
├─ packs/                         ← 放手动下载的 Pianobook zip（见 §3）
└─ tools/
   ├─ pylibs/                     pedalboard, numpy, pretty_midi, ...
   ├─ decent-sampler/DecentSampler/64-bit/VST3/DecentSampler.vst3/Contents/x86_64-win/DecentSampler.vst3
   ├─ fluidsynth/fluidsynth-v2.6.4-win10-x64-cpp11/bin/fluidsynth.exe
   ├─ soundfonts/
   │   ├─ GeneralUser-GS.sf2                (32,319,396 B)
   │   ├─ FluidR3_GM.sf2                    (148,398,306 B)
   │   └─ Sonatina_Symphonic_Orchestra.sf2   (可选，471.8MB)
   ├─ pianobook/
   │   ├─ FeltFog/Felt & Fog [Free].dsbundle/          ← 7 个 .dspreset + Samples/（245.8MB）
   │   ├─ SoftStringSpurs/Soft String Spurs (DS)/      ← 4 个 .dspreset + Samples/（511MB）
   │   ├─ SoloCelloSpurs/DK Solo Cello  (DS)/          ← 1 个 .dspreset + Samples/（296MB）
   │   └─ DustyWave/dslib_x/Dusty Wave v1.1.1 - Decent Sampler/   ← 7 个 .dspreset + Samples/（38MB）
   └─ tmp/                        渲染临时文件（FluidSynth 不能写系统 %TEMP%，必须放这里）
```

`~/.agents/skills/ai-bgm/` 是 skill 本体（也含 `scripts/`、`examples/`、`references/`）。

## 3. Pianobook 4 个采样库（手动，需免费账号）

Pianobook 的下载需要登录（免费注册），安装脚本无法代下。步骤：

1. 到 [pianobook.co.uk](https://www.pianobook.co.uk/) 注册/登录（免费）；
2. 打开下面 4 个页面，滚到底部 **Downloads** 下载 **Decent Sampler** 版本（别点 Kontakt 版）：

| 库 | 页面 | 下载到的文件（约） |
|---|---|---|
| Felt & Fog | <https://www.pianobook.co.uk/packs/felt-fog/> | `Felt_&_Fog_Free_Edition.zip`（218MB） |
| Soft String Spurs | <https://www.pianobook.co.uk/packs/soft-string-spurs/> | `885_v3_SoftStringSpurs_DanKeen_DecentSampler.zip`（475MB） |
| Solo Cello Spurs | <https://www.pianobook.co.uk/packs/solo-cello-spurs/> | `684490_SoloCelloSpurs_DanKeen_DecentSampler.zip`（274MB） |
| Dusty Wave | <https://www.pianobook.co.uk/packs/dusty-wave/> | `Dusty Wave v1.1.1 - Decent Sampler.zip`（38MB，内含 `.dslibrary`，脚本会自动二次解包） |

3. 把这 4 个 zip 放进 `~/.ai-bgm/packs/`（不登录也能下到的话可忽略登录；文件名保持原样最稳）；
4. 重新运行安装脚本（或只 `powershell -ExecutionPolicy Bypass -File .\install.ps1 -SkipSkill`）：它会把 packs 解压到 `~/.ai-bgm/tools/pianobook/...` 对应位置并校验；
5. `bgm.py doctor` 应显示 `presets ready: 19 / 19`。

> 没有下载器脚本里"按文件名匹配"的硬要求：如果你自己解压，只要层级对得上即可——
> 例：`~/.ai-bgm/tools/pianobook/FeltFog/Felt & Fog [Free].dsbundle/Hoffmann Felted FREE.dspreset`（旁边是 `Samples/` 等）。

## 4. macOS / Linux（未实测，手工步骤）

> 本项目渲染核心（pedalboard、Decent Sampler VST3、FluidSynth、ffmpeg）跨平台，`bgm.py` 也做了路径探测，
> 但作者只在 Windows 上验证过。以下为理论步骤，欢迎 issue/PR 补齐。

1. 安装 Python 3.10+、`ffmpeg`，以及 FluidSynth（macOS：`brew install fluid-synth`；Debian/Ubuntu：`sudo apt install fluidsynth`）。
2. 创建目录：`mkdir -p ~/.ai-bgm/tools/{soundfonts,pianobook,pylibs}`。
3. `pip install --target ~/.ai-bgm/tools/pylibs pedalboard numpy pretty_midi`。
4. 下载 SoundFont（同下表）到 `~/.ai-bgm/tools/soundfonts/`。
5. Decent Sampler：从 <https://store.decentsamples.com/downloads/decent-sampler/versions> 下载 macOS 或 Linux 版，解压到 `~/.ai-bgm/tools/decent-sampler/`；`bgm.py doctor` 会打印探测到的 VST3 路径（macOS 为 `.vst3` bundle、Linux 为 `Contents/x86_64-linux/DecentSampler.so`）。
6. 复制本仓库 `SKILL.md`/`scripts/`/`references/`/`examples/` 到 `~/.agents/skills/ai-bgm/`（或 `~/.claude/skills/` 等）。
7. `python ~/.agents/skills/ai-bgm/scripts/bgm.py doctor` 验证。

## 5. 资产下载源与校验（Windows 一键脚本用到的就是这些）

| 资产 | URL | 校验 / 大小 |
|---|---|---|
| FluidSynth 2.6.4 win10-x64 | `https://github.com/FluidSynth/fluidsynth/releases/download/v2.6.4/fluidsynth-v2.6.4-win10-x64-cpp11.zip` | sha256 `c61d0a5df1228b67efed6d7265ca51075153f6d7edb5d38bbb5fc4b806282ac4`（2.7MB） |
| GeneralUser GS 2.0.3 | `https://raw.githubusercontent.com/mrbumpy409/GeneralUser-GS/main/GeneralUser-GS.sf2` | 32,319,396 B |
| FluidR3_GM | `https://github.com/pianobooster/fluid-soundfont/releases/download/v3.1/FluidR3_GM.sf2` | sha256 `74594e8f4250680adf590507a306655a299935343583256f3b722c48a1bc1cb0`（148,398,306 B） |
| Sonatina Symphonic Orchestra (可选) | `https://ftp.osuosl.org/pub/musescore/soundfont/Sonatina_Symphonic_Orchestra_SF2.zip` | 417,656,133 B（OSUOSL 证书链可能需跳过校验：`ssl._create_unverified_context()`） |
| Decent Sampler 1.48.0 (Windows 免安装) | `https://cdn.decentsamples.com/production/builds/ds/1.48.0/Decent_Sampler-1.48.0-Windows-No-Installer.zip` | 120,306,635 B（CDN 需带浏览器 User-Agent；否则 403） |

Python 依赖：`pedalboard`、`numpy`、`pretty_midi`（会带入 `mido` 等）。验证版本：pedalboard 0.9.26、numpy 2.4.6、pretty_midi 0.2.11.post0。

网络备注（安装脚本已处理）：GitHub 在部分网络需代理（系统代理或 `HTTPS_PROXY`）；PowerShell 5.1 直接访问可能报 schannel 错误 → 脚本用 `-Proxy` 或 Python fetch；Decent CDN 需浏览器 UA。

## 6. 排障

| 现象 | 原因 / 处理 |
|---|---|
| 每次 Pianobook 渲染约 45 秒（插件加载 20s + 采样加载 20s + 渲染 2–3s） | 正常。`load_plugin(initialization_timeout=20)` 会等满；probe 循环等采样加载完。 |
| `AttributeError: 'NoneType' ... <groups>` | 预设 `<groups volume="...">` 带属性，老正则 `<groups>` 匹配不到。`ds_build.build_full_state` 是整段替换。 |
| 无声 / 状态没生效 | 预设或路径含 `&`/中文必须 XML 转义（`ds_build._dict_to_attrs` 已做）；`_samplePath` 要指到**包含 Samples 的目录**。 |
| Felt & Fog 音量很小 | 正常：原始峰值仅 ~0.07；`_write_wav16` 先峰值归一化到 0.89 再 `ffmpeg loudnorm`。 |
| 播到一半突然断 | `SSS Core` 没设 release，note-off 后快收；留长音（≥8 拍）+ 4–7 秒尾音；需要淡出用 ffmpeg `afade`。 |
| `FluidSynth ... Failed to open audio file` | Windows 的 `%TEMP%` 写不了 → 本代码把临时目录放 `<TOOLS>/tmp`。 |
| `doctor` 说 `presets ready: 0 / 19` | 没装 Pianobook 库；见 §3。只跑 SF2 也可以（`RESULT: OK (partial)`）。 |
| ffmpeg loudnorm 后 I 值 −16.4 不是 −16 | 单遍 loudnorm ±0.5 LU 误差，正常。 |
| `irm : 无法连接` / GitHub 超时 | 设系统代理或 `HTTPS_PROXY`；或手动下载 `install.ps1` 用 `-File` 运行。 |

## 7. 来源与致谢

- 渲染机制参考：[SarutobiSasuke8/lmms-mcp](https://github.com/SarutobiSasuke8/lmms-mcp) 的 `sampler/ds_state.py` / `vst3-render.py`（思路：pedalboard 加载 Decent Sampler VST3 → 改 JUCE `VC2!` 状态里的预设/样本路径）。本项目的 `ds_build.py` 改为「整段预设替换」，保留 `<effects>`/`<buses>`。
- Decent Sampler：<https://www.decentsamples.com/>（免费，作者 David Hilowitz）
- FluidSynth：<https://github.com/FluidSynth/fluidsynth>（LGPL-2.1）
- GeneralUser GS：<https://github.com/mrbumpy409/GeneralUser-GS>（可商用）
- FluidR3_GM：<https://github.com/pianobooster/fluid-soundfont>（MIT）
- Sonatina Symphonic Orchestra：<https://github.com/peastman/sso>（CC Sampling Plus 1.0）
- Pianobook 4 个库：pianobook.co.uk 各作者页面。
