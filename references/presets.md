# 预设与音源清单（ai-bgm）

> 采集/验证日期：**2026-12-18 ~ 12-19**（Windows 11 + Python 3.11，全部已真实渲染验证）。
> 路径前缀：`TOOLS` = `<AI_BGM_HOME>\tools`（默认 `~/.ai-bgm/tools`）。`bgm.py doctor` 会打印实际使用的路径。

## 1. Pianobook / Decent Sampler（引擎 `decent`）

每个别名 = 一个 `.dspreset` 预设 + 一个采样根目录。`bgm.py render` 会把预设 XML 整体注入 Decent Sampler VST3 状态再离线渲染。

### 1.1 Felt & Fog — 电影感毛毡钢琴（7 预设，采样 245.8MB，音域 12–110）

| 别名 | 实际预设 | 启用的层 | 说明 / 建议 |
|---|---|---|---|
| `feltfog/hoffmann` | Hoffmann Felted FREE | Felted Piano | **纯毛毡钢琴**；口播/评测首选 |
| `feltfog/brian-eno` | Brian Eno's Fav | Felted Piano + Minimal Swarm + Resonator | 钢琴 + 氛围层（厚、电影感） |
| `feltfog/passing-thoughts` | Passing Thoughts FREE | Felted Piano + Minimal Swarm + Resonator | 同上层组合 |
| `feltfog/darkside` | The Darkside FREE | Felted Piano + Minimal Swarm + Resonator | 偏暗 |
| `feltfog/unheimisch` | Unheimisch FREE | Felted Piano + Minimal Swarm + Resonator | — |
| `feltfog/lovely-swarm` | Lovely Swarm FREE | Minimal Swarm | 纯氛围（无钢琴） |
| `feltfog/frosty-fog` | Frosty Fog FREE | Minimal Swarm + Resonator | 纯氛围，无钢琴、慢起音（attack 6.5s+），声音很轻 |

> Felted Piano 为采样钢琴；Minimal Swarm / Resonator 是长起音（3–7s）的氛围层。预设自带混响/延迟总线（effects/buses），已随预设整体保留。

### 1.2 Soft String Spurs — 中提琴 spurs（4 预设，采样 511MB，音域 48–84 全音阶采样、lo/hi 1–126）

| 别名 | 实际预设 | 说明 |
|---|---|---|
| `softstrings/core` | SSS Core | 四层动态长音（Level 1–4）；**弦乐铺底首选** |
| `softstrings/harmonics` | SSS Harmonics | 自然泛音（4 个音） |
| `softstrings/swells` | SSS Swells | 渐强弓 swell |
| `softstrings/swells-multi` | SSS Swells Multi | 多层 swell |

> group 未显式写 attack/release（用 DS 默认）。适合**长音和弦**（每和弦 8 拍或更久），8 小节约 27s。

### 1.3 Solo Cello Spurs — 独奏大提琴（1 预设，采样 296MB，音域 36–84）

| 别名 | 实际预设 | 说明 |
|---|---|---|
| `cello/spurs` | DK Solo Cello Spurs | 独奏大提琴演化长音；**attack 1.0s / release 1.2s**；全音阶采样；低音铺底 + 单线旋律都行 |

### 1.4 Dusty Wave — 氛围合成 pad（7 预设，采样 38MB，音域 30–96）

| 别名 | 实际预设 | 启用层（tags） | 说明 |
|---|---|---|---|
| `dusty/01-strange-fruit` | 01_Strange Fruit (Pad) | Pad 3L + Pad 8R + Sub Osc Oct/Fifth | 氛围 pad |
| `dusty/02-caveman` | 02_Caveman (Pad) | Pad 4L + Pad 3R | 氛围 pad |
| `dusty/03-resources` | 03_Resources (Pad) | Pad 1 L/R + Sub Osc Oct | 氛围 pad |
| `dusty/04-explorer` | 04_Explorer (Pad) | Pad 6L + Pad 4R + Sub Osc Oct | **科技/探索感（示例用过）** |
| `dusty/05-spooky-house` | 05_Spooky House (Pad) | Pad 2L + Pad 7R + Sub Osc Oct/Fifth | 悬疑/恐怖 |
| `dusty/06-conclusion` | 06_Conclusion (Pad) | Pad 3L + Pad 6R + Sub Osc Oct | 收尾感 |
| `dusty/07-platform` | 07_Platform (Keys) | Pad 3R + Sub Osc Oct | 偏“键盘”质感 |

> Dusty Wave 的 group 包络：attack 1.9–2.7s、release 2.0s、loop 交叉淡化；**必须用长音（4–8 拍）**才听得出效果。`.dslibrary` 是 zip 格式，安装脚本会解包到 `...\DustyWave\dslib_x\`。

## 2. SF2 / FluidSynth（引擎 `sf2`）

| 别名 | 文件（`TOOLS/soundfonts/`） | 体积 | 说明 |
|---|---|---|---|
| `sf2/generaluser` | GeneralUser-GS.sf2 | 30.8 MB | GM 通用，轻快简洁；许可明确可商用 |
| `sf2/fluidr3` | FluidR3_GM.sf2 | 141.5 MB | GM 通用，更饱满厚实；MIT |
| `sf2/sso` | Sonatina_Symphonic_Orchestra.sf2 | 471.8 MB | 交响管弦（弦乐/铜管/木管/定音鼓）；CC Sampling Plus 1.0（`-WithSSO` 或手动下载） |

> SF2 走 `pretty_midi` 写 MIDI → `fluidsynth -ni -F out.wav ...` → loudnorm。适合快速通用音乐/小品；要真实采样质感（钢琴/弦乐/pad）用上面的 Pianobook 引擎。

## 3. 音色 / 使用边界速查

- **想「钢琴」** → `feltfog/hoffmann`（纯）、`feltfog/brian-eno`（+氛围）；**别**用 `frosty-fog` 找钢琴（没有钢琴层）。
- **想「宽弦乐铺底」** → `softstrings/core`；**想「独奏旋律/情绪」** → `cello/spurs`；**想「科技/空间 pad」** → `dusty/04-explorer`。
- 统一用 **Am–F–C–G** 作演示和声；实际可按需求换和弦，只要音符落在各库音域内。
- 许可证：Pianobook 各库许可以库页面为准（对外发行前核对作者页面 / Read Me）；SF2 见上表。
