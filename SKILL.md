---
name: ai-bgm
description: "给口播/评测/宣传/叙事视频或游戏制作 BGM 背景音乐（AI 配乐）：用本机离线渲染管线出成品 WAV。引擎一 = Pianobook 真实采样库（毛毡钢琴 Felt & Fog、中提琴弦乐 Soft String Spurs、独奏大提琴 Solo Cello Spurs、氛围 pad Dusty Wave）经 Decent Sampler VST3 无头渲染；引擎二 = SoundFont（GeneralUser GS / FluidR3 / Sonatina 交响）经 FluidSynth 渲染。当用户需要「配乐 / BGM / 背景音乐 / 口播视频配乐 / 生成一段音乐 / 做个伴奏」时使用。"
---

# ai-bgm：离线无头 BGM 渲染

**一句话**：写一份 `score.json`（音符 + 拍速 + 预设） → 一条命令 → 得到响度归一化的成品 WAV。全程命令行离线、不需要打开 DAW、不需要手点任何界面。

> 需要本机已装好（`install.ps1` 一键装）。开工先跑 `doctor`；缺失时看 [references/setup.md](references/setup.md)（精简）或逐项详细的音源下载安装说明 [docs/SOUND_SOURCES.md](docs/SOUND_SOURCES.md)（含每个音源的下载地址/放置位置/校验/FAQ）。

## 1. 什么时候用

- 用户要**口播/评测/产品介绍视频的 BGM**、宣传片/纪录片/叙事配乐、游戏/氛围配乐
- 用户说「配乐 / BGM / 背景音乐 / 伴奏 / 用钢琴或弦乐铺一段」
- 需要**可复用、可迭代、版权干净**的原创 BGM（不是黑盒出歌，也不是素材库）

不适用：带歌词/人声的完整歌曲；需要 DAW 级精修混音 + 第三方 VST 的成片（这里只做 BGM 生成 + 预设自带混响，最终混音另做）。

## 2. 快速开始（3 步）

下文 `<SKILL>` = 本 skill 所在目录（安装后为 `~/.agents/skills/ai-bgm`；PowerShell 里写 `"$env:USERPROFILE\.agents\skills\ai-bgm"`）。

```powershell
# 0. 自检（应输出 RESULT: ALL OK 或 OK (partial)） / 看全部预设别名
python "<SKILL>\scripts\bgm.py" doctor
python "<SKILL>\scripts\bgm.py" list

# 1. 复制一份 examples 里的 score 改，或按 §4 写新的 score.json

# 2. 渲染 → WAV + 质检 JSON（默认输出到 <当前目录>\outputs\bgm\<score 名>.wav）
$env:PYTHONIOENCODING='utf-8'
python "<SKILL>\scripts\bgm.py" render "<SKILL>\examples\dusty-04-explorer.json"
#   score 里 "out" 或 --out 可指定输出路径（相对路径按当前目录解析，或被 AI_BGM_WORKSPACE 覆盖）
```

渲染完会打印一行 JSON：`{"ok": true, "out": "...wav", "I_LUFS": -16.4, "TP_dBFS": -1.5, "LRA": 4.0, "energy_2s_dBFS": [...] }`。

**耗时**：Decent 引擎每轨约 **45 秒**（VST3 初始化 20s + 采样加载 20s + 渲染 2–3s）；SF2 引擎约 2–5 秒。一次只跑一轨，别并发多轨（内存）。

## 3. 引擎与预设怎么选（按场景）

| 需求 | 推荐 preset | 备注 |
|---|---|---|
| 口播/评测 BGM（温柔、不抢话） | `feltfog/hoffmann` | 纯毛毡钢琴 |
| 口播/评测（科技/空间感开场） | `dusty/04-explorer` | 氛围 synth pad |
| 叙事/纪录片/品牌片（宽弦乐铺底） | `softstrings/core` | 中提琴 spurs 长音 |
| 情绪/故事/悬疑/深沉 | `cello/spurs` | 独奏大提琴 |
| 钢琴 + 氛围层（更厚、电影感） | `feltfog/brian-eno` / `feltfog/passing-thoughts` | 钢琴 + Swarm + Resonator |
| 纯氛围（无钢琴） | `feltfog/lovely-swarm` / `feltfog/frosty-fog` | frosty-fog 起音极慢、音量小 |
| 通用流行/轻快/需要鼓与贝斯 | `sf2/fluidr3` 或 `sf2/generaluser` | SF2 引擎，见 §5 |
| 交响/史诗/颁奖感 | `sf2/sso` | Sonatina 交响管弦 |

全部别名与备注见 [references/presets.md](references/presets.md)（19 个 Pianobook 预设 + 3 个 SF2）。

> 如果 `doctor` 提示 Pianobook 预设缺失：Pianobook 的包需要免费账号登录后手动下载（见 [references/setup.md](references/setup.md)「Pianobook 4 个库」）。SF2 引擎装完即可用。

## 4. Score JSON 格式

```json
{
  "title": "可选，说明用",
  "engine": "decent",
  "preset": "feltfog/hoffmann",
  "bpm": 86,
  "duration": 27.3,
  "loudness": -16,
  "out": "outputs/bgm/MyBgm.wav",
  "notes": [
    {"pitch": 48, "start": 0, "dur": 3.9, "vel": 66},
    {"pitch": 55, "start": 0, "dur": 2.4, "vel": 56}
  ]
}
```

- `start` / `dur` 单位是**拍**（beats）；秒 = 拍 × 60 / bpm。
- `pitch` = MIDI 音高（C4=60，A4=69，C3=48）；`vel` 1–127（钢琴 50–70、铺底 65–80，太大会刺耳）。
- `duration` 省略会自动算（最后音符结束 + 4.5s）；建议手动给足：**最后音符结束 + 4~7 秒尾音**（pad/弦乐 6–7s，钢琴 4–5s）。
- `loudness` 默认 −16 LUFS（口播/平台安全值）；`out` 相对当前目录解析。
- 临时用没登记的 `.dspreset`：`"preset": "C:/.../xxx.dspreset"`（可配 `"sample_dir"`；不写就取 dspreset 所在目录）。

**SF2 引擎**（多轨 + program 号；`drum:true` 时 pitch 是 GM 鼓号）：
```json
{
  "engine": "sf2", "preset": "sf2/fluidr3", "bpm": 105, "duration": 21.3,
  "tracks": [
    {"name": "pad",   "program": 89, "notes": [ ... ]},
    {"name": "bass",  "program": 33, "notes": [ ... ]},
    {"name": "drums", "drum": true,  "notes": [{"pitch": 36, "start": 0, "dur": 0.15, "vel": 72}, ...]}
  ]
}
```
（`notes` 每项也可简写为 `[pitch, start, dur, vel]`；也认 `p`/`t`/`d`/`v` 键名。GM 鼓号：kick 36、snare 38、closed hat 42、ride 51、crash 49。）

**用 Python 生成 notes**：`scripts/score_lib.py`（`note / sustain / chord_arpeggio / melody / merge / save`），`sys.path.insert(0, r"<SKILL>\scripts")` 后 `from score_lib import *`。

可直接改的示例（`examples/`）：
- `feltfog-hoffmann.json`（86 BPM 钢琴，80 音）
- `softstrings-core.json`（70 BPM 弦乐，28 音）
- `cello-spurs.json`（72 BPM 大提琴，23 音）
- `dusty-04-explorer.json`（80 BPM pad，27 音）← 最接近「科技感口播 BGM」
- `sf2-fluidr3-pop.json`（105 BPM 四轨：pad+bass+piano+drums，168 音）

## 5. 编曲配方（已实测的参数，直接套用）

通用：**8 小节循环**，4/4；**Am–F–C–G**（A 小调）或 **C–Am–F–G** 是安全的通用进行。
口播 BGM 要**低密度、少中频打架**：一次只留 1 个主角 + 1 个垫底；速度 70–100。

**A. 毛毡钢琴（`feltfog/hoffmann`）· 86 BPM · 8 小节**
每小节约和弦 `[bass] + [tones 6 个升序]`；`bass` 第 0 拍长音 3.9 拍、vel≈66；`tones[0]` 软锚点 3.8 拍 vel≈48；
8 个八分音符（step=0.5 拍，dur 2.4 拍，vel 56 + 重音 `[4,0,2,0,6,0,2,0]`）按下标序列 `[0,2,3,4,2,3,4,5]` 滚动（末小节 `[0,2,3,4,2,3,5,4]`）。
和弦参考：C `[55,60,64,67,71,76]`；Am `[52,57,60,64,67,72]`；F `[53,57,60,64,65,69]`；G `[50,55,59,62,64,67]`。`duration ≈ 27`。

**B. 中提琴弦乐（`softstrings/core`）· 70 BPM · 8 小节**
每和弦 2 小节：6 个长音（vel 78 根 / 70 其余），dur **7.95 拍**；和弦第 2 小节加 1 个高八度点缀（vel 52，dur 3.9）。
参考：Am `[45,52,57,60,64,69]`+76–81；F `[41,48,53,57,60,65]`+77；C `[48,55,60,64,67,72]`+84；G `[43,50,55,59,62,67]`+79。`duration ≈ 32`。

**C. 独奏大提琴（`cello/spurs`）· 72 BPM · 8 小节**
低音床：`[45,52]` / `[41,48,57]` / `[48,55,64]` / `[43,50,59]`，dur 7.9 拍 vel 66；
旋律（vel 88）：`E4 4拍 · C4 2 · D4 2 · C4 4 · A3 2 · C4 2 · E4 4 · G4 2 · E4 2 · D4 4 · B3 2 · D4 2`。`duration ≈ 33`。

**D. 氛围 pad（`dusty/04-explorer`）· 80 BPM · 8 小节**
每和弦 2 小节：5–6 个长音 dur 8.3 拍（根 vel 80、其余 72）；每和弦第二小节起高音闪烁（`E5=76 / C5=72 / G5=79 / D5=74`，dur 5.5，vel 62）。`duration ≈ 31`。
pad 起音 2s：前 2s 声音渐起属正常。

**E. SF2 通用四轨**：`sf2/fluidr3`，105 BPM，8 小节 Am–F–C–G；pad(program 89) 每小节和弦 dur≈4；bass(33) 每拍根音 dur 0.9；piano(0) 第 0、2 拍点缀 vel 50–55；drums 见示例 `sf2-fluidr3-pop.json`。

**换和弦/换情绪**：保持节奏图案，只换和弦数组；或同进行换 preset（A↔B↔C↔D 都兼容 Am–F–C–G）。

## 6. 验收（每次交付前必须过）

用 render 打印的 JSON 或 `bgm.py qa <wav>` 自查：
1. **响度**：`I_LUFS` 在 −16 ± 0.7；`TP_dBFS` ≤ −1.5（不削波）。
2. **时长**：`duration_s` 与需求一致（口播 BGM 常见 15–40s；要循环就裁到小节边界）。
3. **无空洞**：`energy_2s_dBFS` 中段不应有连续 ≤ −45 dBFS 的静音段（结尾自然衰减除外；开头 1 个窗口 ≤ −30 可接受，因慢起音）。
4. 听感：交付时把 WAV 呈现给用户试听，并附「预设 + BPM + 时长 + 响度」参数。

`energy_2s_dBFS` 里「满段 → 尾音渐弱 → −120（纯静音）」是正常的。

## 7. 踩坑/注意事项（代码已处理，改脚本时别踩回去）

- **预设 `<groups>` 带属性**（`<groups volume="...">`）：不能用 `<groups>` 的旧正则；`ds_build.build_full_state` 是把**整段预设 XML** 替换进 VST3 状态（保留 `<effects>`/`<buses>`，否则混响/延迟总线丢）。
- **路径含 `&`/中文**：拼 XML 属性必须转义（`ds_build._dict_to_attrs` 做了）。`_samplePath` 必须指到**含 Samples 的目录**（不是 dspreset 文件路径）。
- **别把 `frosty-fog` 当钢琴用**：它只启用 Minimal Swarm+Resonator（无钢琴层、慢起音）。要钢琴用 `feltfog/hoffmann` 或 `brian-eno`/`passing-thoughts`。
- **`.dslibrary` = zip**：Dusty Wave 需先解包（安装脚本会解到 `dslib_x`）。
- **别动 `~/.ai-bgm/tools`**（共享资产）；**别 `pip install` 到系统**（依赖在 `<TOOLS>/pylibs`，`bgm.py` 自动加 sys.path）。
- **Windows `%TEMP%` 坑**：FluidSynth 打不开系统临时目录里的输出文件 → 临时文件都放 `<TOOLS>/tmp`（代码已处理）。
- **Dusty pad/弦乐是长音素材**：dur 太短会像"没出声"（起音 1.9–3s），请用 4–8 拍长音。
- 需要淡入淡出/裁剪切段：`ffmpeg -i in.wav -af "afade=t=in:st=0:d=0.3,afade=t=out:st=20:d=2" out.wav`（本管线只做响度归一化）。
- **版权**：Pianobook 各库许可以作者页面为准（对外发布前核对）；SF2 已注明（GeneralUser 可商用 / FluidR3 MIT / SSO CC Sampling Plus 1.0）。生成物为原创编曲。
- 本机没有 `ffmpeg` 时：渲染仍可完成，但不会响度归一化（`I_LUFS` 为 null）；装上 ffmpeg 后重渲染即可。

## 8. 环境变量（可选，脚本都自动探测）

| 变量 | 默认 | 说明 |
|---|---|---|
| `AI_BGM_HOME` | `~/.ai-bgm` | 安装根目录 |
| `AI_BGM_TOOLS` | `~/.ai-bgm/tools` | 资产目录（pianobook/ soundfonts/ decent-sampler/ fluidsynth/ pylibs/） |
| `AI_BGM_WORKSPACE` | 当前目录 | `out` 相对路径解析基准 & 默认输出目录的父目录 |
| `AI_BGM_OUT` | `<WS>/outputs/bgm` | 默认输出目录 |
| `AI_BGM_DECENT_VST3` / `AI_BGM_FLUIDSYNTH` | 自动探测 | 显式指定插件/可执行文件 |

## 9. 新增一个采样库（扩展）

1. 下载 `.dspreset` 库 → 解压到 `<TOOLS>\pianobook\<短名>\`（若为 `.dslibrary` 先 zip 解包）；
2. 找到 `.dspreset` 与采样根目录（含 `Samples/` 的那层）；
3. 在 `<SKILL>\scripts\bgm.py` 的 `PRESETS` 加一行：`"短名/别名": _p(采样根目录, "xxx.dspreset", "显示名", "描述")`；
   或者临时 score 里直接写 `"preset": "<路径>.dspreset"`；
4. `bgm.py doctor` 和一次 `render` 验证。

`scripts/` 内文件：`bgm.py`（CLI）、`ds_state.py`（JUCE 状态编解码）、`ds_build.py`（预设→状态）、`score_lib.py`（编曲辅助）。资产安装与重装见 [references/setup.md](references/setup.md)，预设明细见 [references/presets.md](references/presets.md)，5 个示例在 `examples/`。
