# ai-bgm — 给 AI agent 用的离线 BGM 配乐流水线

> 写一份 `score.json` → 一条命令 → 响度归一化的成品 WAV。
> 不用开 DAW、不用点界面、不调用任何在线 AI 服务；确定性、可复现、可批量。

<p>
  <img alt="platform" src="https://img.shields.io/badge/platform-Windows%2010%2F11%20x64%20(tested)-1f6feb">
  <img alt="python" src="https://img.shields.io/badge/python-3.10%2B-3776ab">
  <img alt="license" src="https://img.shields.io/badge/license-MIT-green">
</p>

[English summary](#english-summary) · [安装](#一行安装windows) · [给-agent-用](#给-ai-agent-用) · [示例](#示例与试听) · **[音源下载安装详解](docs/SOUND_SOURCES.md)**

---

## 这是什么

**ai-bgm** 把「用真实采样乐器给口播 / 评测 / 宣传 / 叙事视频配 BGM」这件事，固化成一个 **AI agent 可调用、人也可直接运行** 的命令行流水线：

- **双渲染引擎**
  1. `decent` — **Pianobook 真实采样库**（毛毡钢琴 Felt & Fog、中提琴弦乐 Soft String Spurs、独奏大提琴 Solo Cello Spurs、氛围 pad Dusty Wave）→ 注入 **Decent Sampler VST3** 状态，经 pedalboard 无头离线渲染；
  2. `sf2` — **SoundFont**（GeneralUser GS / FluidR3 / Sonatina 交响管弦）→ `pretty_midi` 写 MIDI → **FluidSynth** 命令行渲染。
- **固定 45 秒出片**：VST3 初始化 20s + 采样加载 20s + 渲染 2–3s（SF2 引擎 2–5s）。
- **自带质检**：渲染完自动测响度 `LUFS` / 真峰值 `dBFS` / 时长 / 每 2 秒能量线，确保「−16 LUFS 左右、不削波、没有空洞」。
- **Agent Skill**：SKILL.md 符合 [Agent Skills](https://code.claude.com/docs/en/skills) 格式（`name` + `description` + 脚本 + 参考文档），DSH / Codex 等会自动发现；里面带了 **5 套实测编曲配方**（钢琴体 / 弦乐体 / 大提琴体 / pad 体 / SF2 多轨体）与验收标准，agent 拿到就能编。

> 为什么不是 Suno 那类生成式？见 [为什么用离线采样](#为什么用离线采样而不是生成式-ai-音乐). 简短说：**版权干净、确定可复现、可批量、可精确控制每个声部**。

---

## 一行安装（Windows）

在 PowerShell 里运行（普通权限即可，**约 2–5 分钟**，视网速）：

```powershell
irm https://raw.githubusercontent.com/UPLUSX/ai-bgm/main/install.ps1 | iex
```

它会自动：

1. 把 skill 装进 `~/.agents/skills/ai-bgm`（DSH 与 Codex 的 USER 级 skills 目录；检测到 `~/.claude`、`~/.workbuddy`、`~/.codebuddy` 也会顺手复制过去）；
2. 把仓库副本放到 `~/.ai-bgm/repo`；
3. 用 pip 把 `pedalboard / numpy / pretty_midi` 装进 `~/.ai-bgm/tools/pylibs`（不污染系统 Python）；
4. 下载 **FluidSynth 2.6.4**、**GeneralUser GS**、**FluidR3_GM**（`-WithSSO` 追加 Sonatina 交响 471MB）、**Decent Sampler 1.48.0**；
5. 检测并尝试用 winget 安装 `ffmpeg`（缺了也能跑，只是跳过响度归一化）；
6. 自动解压你放进 `~/.ai-bgm/packs/` 的 Pianobook 包；
7. 跑一遍 `bgm.py doctor` 并打印下一步。

> 网络：自动读取系统代理（Windows 注册表 `ProxyServer`）或 `HTTPS_PROXY` 环境变量，国内网络 / Clash 用户无需额外设置。
> 需要 **Python 3.10+**（`python` 在 PATH 上；没有的话请先装 [Python](https://www.python.org/downloads/)）。
> **每个音源是什么、去哪下、放哪、怎么校验、装不上怎么办 → 逐项详解见 [docs/SOUND_SOURCES.md](docs/SOUND_SOURCES.md)。**

<details>
<summary>可选项（需先下载 <code>install.ps1</code> 到本地；系统执行策略限制时用 <code>powershell -ExecutionPolicy Bypass -File</code>）</summary>

```powershell
# 下载脚本到本地（例：用浏览器打开 https://github.com/UPLUSX/ai-bgm/blob/main/install.ps1 另存，或：）
# Invoke-WebRequest https://raw.githubusercontent.com/UPLUSX/ai-bgm/main/install.ps1 -OutFile install.ps1

powershell -ExecutionPolicy Bypass -File .\install.ps1 -WithSSO        # 额外下载 Sonatina 交响 SF2（471MB）
powershell -ExecutionPolicy Bypass -File .\install.ps1 -SkipAssets     # 只更新 skill / 仓库副本
powershell -ExecutionPolicy Bypass -File .\install.ps1 -SkipSkill      # 只装资产，不动 agent skills
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Force          # 已存在也强制重新下载
powershell -ExecutionPolicy Bypass -File .\install.ps1 -HomeDir "D:\ai-bgm"
powershell -ExecutionPolicy Bypass -File .\install.ps1 -IndexUrl "https://pypi.tuna.tsinghua.edu.cn/simple"   # pip 换源
```

> `irm ... | iex` 不需要改执行策略（不落盘）；直接 `.\install.ps1` 在某些机器会被 ExecutionPolicy 拦下，所以上面统一用 `-ExecutionPolicy Bypass -File`。
> 若 `irm` 本身连不上 GitHub（国内网络）：在系统里开启代理，或设 `$env:HTTPS_PROXY`，或先从浏览器下载 `install.ps1` 再运行。

</details>

### 安装完：验证

```powershell
$env:PYTHONIOENCODING='utf-8'
python "$env:USERPROFILE\.agents\skills\ai-bgm\scripts\bgm.py" doctor
python "$env:USERPROFILE\.agents\skills\ai-bgm\scripts\bgm.py" render "$env:USERPROFILE\.agents\skills\ai-bgm\examples\sf2-fluidr3-pop.json"
```

第一条应输出 `RESULT: ALL OK`（或 `OK (partial)`：只装了 SF2 引擎也算可用）；第二条几秒后会在当前目录的 `outputs/bgm/sf2-fluidr3-pop.wav` 出片。

### 想用 Pianobook 的钢琴 / 弦乐 / 大提琴 / pad（更强质感，推荐）

Pianobook 的包需要**免费注册登录**后手动下载（脚本无法代下）。20 秒搞定：

1. 登录 [pianobook.co.uk](https://www.pianobook.co.uk/)，打开下面 4 个页面，滚到底部 **Downloads** 下载 **Decent Sampler** 版本（别下 Kontakt 版）：
   - [Felt & Fog](https://www.pianobook.co.uk/packs/felt-fog/) — 电影感毛毡钢琴
   - [Soft String Spurs](https://www.pianobook.co.uk/packs/soft-string-spurs/) — 中提琴弦乐铺底
   - [Solo Cello Spurs](https://www.pianobook.co.uk/packs/solo-cello-spurs/) — 独奏大提琴
   - [Dusty Wave](https://www.pianobook.co.uk/packs/dusty-wave/) — 氛围合成 pad
2. 把 4 个 zip 丢进 `~/.ai-bgm/packs/`；
3. 再跑一次安装命令（或 `.\install.ps1 -SkipSkill`）——脚本会自动解压到正确位置并校验；
4. `bgm.py doctor` 显示 `presets ready: 19 / 19` 即可。

---

## 给 AI agent 用

安装后 **DSH / Codex** 会在技能目录里自动看到 `ai-bgm`（`~/.agents/skills/ai-bgm/SKILL.md`）；Claude Code、WorkBuddy、CodeBuddy 的用户目录也会被安装脚本写入副本（如未自动出现：直接让 agent 读 `~/.agents/skills/ai-bgm/SKILL.md`）。

然后你只需要说一句：

> **用 ai-bgm 给这期口播配一段 30 秒的科技感 BGM，温柔一点、别抢人声。**

agent 会自己选预设 → 写 `score.json` → `bgm.py render` → 按 SKILL.md 的验收线检查 LUFS / 峰值 / 能量线 → 把 WAV 交给你。

**你（或任何 agent）直接跑命令行：**

```powershell
$bgm = "$env:USERPROFILE\.agents\skills\ai-bgm\scripts\bgm.py"

python $bgm list                                        # 19 个采样预设 + 3 个 SF2 音源
python $bgm doctor                                      # 环境自检
python $bgm render path\to\my-score.json                # 渲染 + 自动质检
python $bgm render my-score.json --out D:\bgm\out.wav   # 指定输出
python $bgm qa existing.wav                             # 单独质检任意 WAV
```

### Score JSON 长什么样

```json
{
  "engine": "decent",
  "preset": "dusty/04-explorer",
  "bpm": 80,
  "duration": 31.0,
  "loudness": -16,
  "out": "outputs/bgm/tech-intro.wav",
  "notes": [
    {"pitch": 45, "start": 0,   "dur": 8.3, "vel": 80},
    {"pitch": 52, "start": 0,   "dur": 8.3, "vel": 72},
    {"pitch": 60, "start": 0,   "dur": 8.3, "vel": 72},
    {"pitch": 64, "start": 0,   "dur": 8.3, "vel": 72},
    {"pitch": 69, "start": 0,   "dur": 8.3, "vel": 72}
  ]
}
```

- `start` / `dur` 单位是**拍**（beats）；秒 = 拍 × 60 / bpm。
- `pitch` = MIDI 音高（C4=60、A4=69、C3=48）；`vel` 1–127。
- `duration` 省略会自动算（最后音符结束 + 4.5s）；建议手动给足尾音（钢琴 +4~5s，pad/弦乐 +6~7s）。
- `out` 相对当前目录；`--out` 可覆盖；`loudness` 默认 −16 LUFS。
- SF2 引擎用 `"tracks": [{"program": 89, "notes": [...]}, {"drum": true, ...}]`。

**不想手写音符**：`scripts/score_lib.py` 提供 `note / sustain / chord_arpeggio / melody / merge` 小工具，用 Python 几行就能生成 `notes` 再 `json.dump`。完整格式、编曲配方（可直接套用的参数）和验收标准都在 [`SKILL.md`](SKILL.md)。

### 输出质检怎么看

`render` 最后会打印一行 JSON：

```json
{"ok": true, "out": "...\\outputs\\bgm\\xxx.wav", "elapsed_s": 47.7, "engine": "decent", "preset": "04 Explorer (Pad)",
 "bpm": 80.0, "duration": 31.0, "I_LUFS": -16.0, "TP_dBFS": -2.2, "LRA": 5.6, "duration_s": 31.0, "MB": 5.68,
 "energy_2s_dBFS": [-21.5, -18.0, ..., -44.8, -96.3]}
```

验收线（SKILL.md §6）：`I_LUFS` = −16 ± 0.7、`TP_dBFS` ≤ −1.5、`duration_s` 符合要求、`energy_2s_dBFS` 中段无连续静音段。

---

## 示例与试听

`examples/` 里有 5 份可直接 `render` 的 score（同一条 **Am–F–C–G** 和声骨架，方便横向比音色）：

| 示例文件 | 引擎 / 预设 | 速度 | 时长 | 说明 | 试听 |
|---|---|---|---|---|---|
| `feltfog-hoffmann.json` | decent · Felt & Fog `Hoffmann Felted` | 86 BPM | 27.3s | 纯毛毡钢琴分解和弦 · 口播/评测首选 | [▶ demos/01-feltfog-piano.mp3](demos/01-feltfog-piano.mp3) |
| `softstrings-core.json` | decent · Soft String Spurs `SSS Core` | 70 BPM | 32.4s | 中提琴弦乐长音铺底 | [▶ demos/02-softstrings.mp3](demos/02-softstrings.mp3) |
| `cello-spurs.json` | decent · Solo Cello Spurs | 72 BPM | 33.2s | 大提琴低音铺底 + 慢旋律 | [▶ demos/03-cello-spurs.mp3](demos/03-cello-spurs.mp3) |
| `dusty-04-explorer.json` | decent · Dusty Wave `04_Explorer` | 80 BPM | 31.0s | 氛围 synth pad · 科技/评测感 | [▶ demos/04-dusty-pad.mp3](demos/04-dusty-pad.mp3) |
| `sf2-fluidr3-pop.json` | sf2 · FluidR3_GM（4 轨） | 105 BPM | 23.3s | pad+bass+piano+drums · 轻快通用 | （装完即可渲染） |

> 以上 4 条 Pianobook demo 全部是**同一条 Am–F–C–G 进行**在不同采样库下的真实输出（−16 LUFS、无削波）。mp3 仅作试听，实际产物是 48kHz 16-bit WAV。

**19 个 Pianobook 预设**：Felt & Fog ×7（纯钢琴 / 钢琴+氛围 / 纯氛围）、Soft String Spurs ×4（Core / Harmonics / Swells / Swells Multi）、Solo Cello Spurs ×1、Dusty Wave ×7（7 种 pad 预设）。明细与选择建议见 [`references/presets.md`](references/presets.md)。

---

## 安装后的目录 / 环境变量

```
~/.ai-bgm/
├─ repo/                仓库副本（README 等）
├─ packs/               手动下载的 Pianobook zip 放这里
└─ tools/
   ├─ pylibs/           pedalboard / numpy / pretty_midi
   ├─ decent-sampler/   Decent Sampler 1.48.0（VST3）
   ├─ fluidsynth/       FluidSynth 2.6.4（Windows）
   ├─ soundfonts/       GeneralUser-GS.sf2 / FluidR3_GM.sf2 / Sonatina_Symphonic_Orchestra.sf2
   ├─ pianobook/        FeltFog / SoftStringSpurs / SoloCelloSpurs / DustyWave
   └─ tmp/              渲染临时文件
~/.agents/skills/ai-bgm/     ← skill 本体（SKILL.md + scripts + examples + references）
```

| 环境变量 | 默认 | 说明 |
|---|---|---|
| `AI_BGM_HOME` | `~/.ai-bgm` | 安装根目录 |
| `AI_BGM_TOOLS` | `$AI_BGM_HOME/tools` | 资产目录（脚本也会自动找 repo 同级的 `.tools` / 当前目录 `.tools`，兼容开发布局） |
| `AI_BGM_WORKSPACE` | 当前目录 | `out` 相对路径解析基准 |
| `AI_BGM_OUT` | `$AI_BGM_WORKSPACE/outputs/bgm` | 默认输出目录 |
| `AI_BGM_DECENT_VST3` / `AI_BGM_FLUIDSYNTH` | 自动探测 | 显式指定插件 / 可执行文件 |

---

## 怎么工作的（技术）

```
score.json ──► bgm.py
                │
                ├─ 引擎 decent ──► 读 .dspreset（预设 XML）
                │                   ├─ 取出 <groups> + effects + buses，整体替换进 Decent Sampler 的 VST3 state
                │                   │  （JUCE "VC2!" 容器：外层 XML → IComponent(base64) → 内层 "VC2!" + <DecentSampler> XML）
                │                   ├─ _samplePath 指向采样根目录（含 Samples/）
                │                   ├─ pedalboard.load_plugin(DecentSampler.vst3) + 轮询探测直到采样加载出声
                │                   └─ plugin(midi_events, duration, 48000, stereo) → 音频
                │
                ├─ 引擎 sf2 ──────► pretty_midi 写 .mid → fluidsynth -ni -F raw.wav sf2 mid
                │
                ├─ 峰值归一化 → ffmpeg loudnorm(I=-16, TP=-1.5, LRA=7) → 48k WAV
                └─ 质检：ebur128 测 I / TP / LRA，扫 2s 能量线，输出 JSON
```

几个关键坑（都已在代码里解决，改代码前请先看 [`references/setup.md`](references/setup.md) §6）：

- **预设里的 `<groups volume="...">` 带属性**，简单的正则替换匹配不到；旧思路只替换 `<groups>` 还会丢掉 `<buses>`/`<effects>`（预设自带的混响/延迟总线）→ 本实现是整段预设替换。
- **`_samplePath` 要指向含 `Samples/` 的目录**（不是 dspreset 文件路径）；路径里的 `&`、中文必须 XML 转义。
- **pedalboard 每次调用会按 state 重建插件**；采样是异步加载的，必须探测「真的出声了」再开始渲染。
- **FluidSynth 在 Windows 上写不了系统 `%TEMP%`** → 临时目录统一放 `<TOOLS>/tmp`。
- **Decent CDN 要浏览器 UA**；GitHub 在部分网络需要代理（安装脚本自动处理）。

---

## 为什么用离线采样，而不是生成式 AI 音乐

| | ai-bgm（本仓库） | Suno 等生成式服务 |
|---|---|---|
| 版权 / 授权 | 开源代码 + 可商用采样库 / SoundFont（逐库看许可）；输出是你自己编排的原创 | 训练数据版权诉讼缠身；多平台已对纯 AI 曲限权 |
| 确定性 | 同一 score 每次渲染完全一致，可版本管理 | 每次生成都不同，不可复现 |
| 控制力 | 每个音符、声部、速度、时长精确到拍 | 提示词，粒度粗、不可解释 |
| 成本 | 一次性下载，之后零成本、离线 | 订阅 / 点数 / 平台条款 |
| 质量上限 | 采样库水平（钢琴/弦乐/大提琴/pad 很能打；没有人声、无现代流行编曲） | 上限高、有人声；但可控性差 |
| 适用 | 口播/评测/纪录片/宣传片/游戏 BGM、批量草稿、可审计的素材 | 要「带人声的成品歌」、脑暴灵感 |

两者可以配合：生成式找灵感 → ai-bgm 做可控制、可复现的器乐版本。

---

## 已知限制

- **没有人声/歌词**（纯器乐）。要完整歌曲请用生成式或真人。
- **Windows 一键安装已验证**；macOS / Linux 的理论步骤写在 [`references/setup.md`](references/setup.md) §4，未实测（欢迎 PR）。
- 每次 Pianobook 渲染固定 ~45s（VST3 初始化 + 采样加载的等待）；这是插件启动成本，不是渲染本身。
- 管线只做响度归一化，不做多段母带/均衡/自动化；成品要更精修请进 DAW 后期。
- Pianobook 库的**商用/署名**条款因作者而异，对外发行前请核对各库页面；本仓库不附带任何采样库文件（安装脚本按官方公开地址下载）。
- `Felt & Fog` / `Soft String Spurs` / `Solo Cello Spurs` / `Dusty Wave` 版权归各位作者；Decent Sampler 由 decent|samples 免费提供；FluidSynth 为 LGPL-2.1；SoundFont 许可见 [`references/setup.md`](references/setup.md) §5。

---

## 目录结构

```
ai-bgm/
├─ SKILL.md                Agent Skill 主文件（何时用 / 快速开始 / 预设选择 / 5 套配方 / 验收 / 踩坑）
├─ install.ps1             Windows 一行安装脚本
├─ scripts/
│   ├─ bgm.py              统一 CLI：list / doctor / render / qa
│   ├─ ds_state.py         Decent Sampler VST3 state（JUCE VC2! + base64）编解码
│   ├─ ds_build.py         .dspreset → 完整 VST3 state（整段替换 + 属性转义）
│   └─ score_lib.py        编曲小工具（sustain / chord_arpeggio / melody / merge）
├─ examples/               5 份可直接 render 的 score（4 个采样库 + 1 个 SF2 多轨）
├─ references/
│   ├─ presets.md          19 个 Pianobook 预设 + 3 个 SF2 的别名、层配置、场景建议
│   └─ setup.md            安装/重装/排障/资产 URL 与校验
├─ demos/                  4 条 demo 的 mp3 试听
└─ LICENSE (MIT)
```

---

## English summary

**ai-bgm** is a tiny, offline, headless BGM rendering toolchain designed for AI agents and humans alike:

```powershell
irm https://raw.githubusercontent.com/UPLUSX/ai-bgm/main/install.ps1 | iex
```

- Renders a JSON score (notes in beats + tempo + preset) into a loudness-normalised (`-16 LUFS`) 48 kHz WAV — no DAW, no clicks, no online AI.
- Engine A: **Pianobook sample libraries** (felt piano, viola/cello spurs, synth pads) via injected **Decent Sampler VST3** state rendered with `pedalboard`.
- Engine B: **SoundFonts** via `midi → FluidSynth`.
- Ships as an [Agent Skill](SKILL.md) (auto-discovered from `~/.agents/skills` by DSH/Codex) with 5 tested arrangement recipes, preset guide, QA gates, and a one-command installer.
- Verified on Windows 11 · Python 3.11 · PowerShell 5.1. macOS/Linux: manual steps in [references/setup.md](references/setup.md) §4 (untested).
- Code is MIT. Sample libraries / SoundFonts / tools have their own licenses and are **not** bundled in this repo.

---

## License

[MIT](LICENSE) © 2026 UPLUSX — applies to the code and documentation in this repository. Third-party assets (sample libraries, SoundFonts, Decent Sampler, FluidSynth, ffmpeg) are downloaded from their official sources by the installer and remain under their own licenses.
