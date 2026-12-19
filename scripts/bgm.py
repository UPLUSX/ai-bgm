#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ai-bgm — offline, headless BGM rendering CLI for AI agents.

Two engines:
  * "decent" (Pianobook / Decent Sampler): a .dspreset sample-library preset is injected into the
    Decent Sampler VST3 state and rendered offline through pedalboard.
  * "sf2" (SoundFont): a MIDI file is rendered with the FluidSynth CLI.

Subcommands:
  list                     list presets / SF2 banks
  doctor                   check environment & assets (prints paths)
  render <score.json>      render a score -> loudness-normalised WAV + QA summary JSON
  qa <wav> [<wav> ...]     measure loudness / true peak / duration of WAV files

Environment overrides (all optional):
  AI_BGM_HOME       default ~/.ai-bgm            (installer home)
  AI_BGM_TOOLS      default $AI_BGM_HOME/tools   (assets: pianobook/, soundfonts/, decent-sampler/, fluidsynth/, pylibs/)
  AI_BGM_PYLIBS     default $AI_BGM_TOOLS/pylibs
  AI_BGM_WORKSPACE  default current directory    (relative `out` paths & default output dir resolve here)
  AI_BGM_OUT        default $AI_BGM_WORKSPACE/outputs/bgm
  AI_BGM_DECENT_VST3 / AI_BGM_FLUIDSYNTH   explicit binary/plugin paths
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave

# ---------------------------------------------------------------------------
# Paths (portable: env -> ~/.ai-bgm/tools -> repo-adjacent .tools -> cwd/.tools)
# ---------------------------------------------------------------------------
def _expand(p):
    return os.path.expanduser(os.path.expandvars(p))


HOME_DIR = _expand(os.environ.get("AI_BGM_HOME", os.path.join("~", ".ai-bgm")))
HERE = os.path.dirname(os.path.abspath(__file__))          # .../scripts
ROOT = os.path.dirname(HERE)                               # skill / repo root


def _is_tools_dir(p):
    if not os.path.isdir(p):
        return False
    return any(os.path.isdir(os.path.join(p, x)) for x in ("pianobook", "soundfonts", "decent-sampler", "fluidsynth", "pylibs"))


def _find_tools():
    env = os.environ.get("AI_BGM_TOOLS")
    if env:
        return _expand(env)
    cands = [
        os.path.join(HOME_DIR, "tools"),
        os.path.join(ROOT, ".tools"),
        os.path.join(os.path.dirname(ROOT), ".tools"),
        os.path.join(os.getcwd(), ".tools"),
    ]
    for c in cands:
        if _is_tools_dir(c):
            return c
    return cands[0]


TOOLS = _find_tools()
PYLIBS = _expand(os.environ.get("AI_BGM_PYLIBS", os.path.join(TOOLS, "pylibs")))
WS = _expand(os.environ.get("AI_BGM_WORKSPACE", os.getcwd()))
OUT_DIR = _expand(os.environ.get("AI_BGM_OUT", os.path.join(WS, "outputs", "bgm")))
SF2_DIR = os.path.join(TOOLS, "soundfonts")
PB = os.path.join(TOOLS, "pianobook")

for _pth in (PYLIBS, HERE):
    if os.path.isdir(_pth) and _pth not in sys.path:
        sys.path.insert(0, _pth)

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

SR = 48000


def _find_decent_vst3():
    env = os.environ.get("AI_BGM_DECENT_VST3")
    if env and os.path.exists(_expand(env)):
        return _expand(env)
    base = os.path.join(TOOLS, "decent-sampler")
    win = os.path.join(base, "DecentSampler", "64-bit", "VST3", "DecentSampler.vst3", "Contents", "x86_64-win", "DecentSampler.vst3")
    lin = os.path.join(base, "DecentSampler", "64-bit", "VST3", "DecentSampler.vst3", "Contents", "x86_64-linux", "DecentSampler.so")
    mac = os.path.join(base, "DecentSampler", "64-bit", "VST3", "DecentSampler.vst3")
    if sys.platform == "darwin":
        cands = [mac, win]
    elif sys.platform.startswith("linux"):
        cands = [lin, mac, win]
    else:
        cands = [win, mac, lin]
    for c in cands:
        if os.path.exists(c):
            return c
    # generic fallback walk (prefer 64-bit and this platform)
    if os.path.isdir(base):
        for r, _d, files in os.walk(base):
            for f in files:
                if f == "DecentSampler.vst3" and "x86_64-win" in r:
                    return os.path.join(r, f)
                if f == "DecentSampler.so" and "x86_64-linux" in r:
                    return os.path.join(r, f)
    return cands[0]


def _find_fluidsynth():
    env = os.environ.get("AI_BGM_FLUIDSYNTH")
    if env and os.path.exists(_expand(env)):
        return _expand(env)
    base = os.path.join(TOOLS, "fluidsynth")
    if os.path.isdir(base):
        for r, _d, files in os.walk(base):
            for f in files:
                if f.lower() in ("fluidsynth.exe", "fluidsynth"):
                    return os.path.join(r, f)
    return shutil.which("fluidsynth") or os.path.join(base, "bin", "fluidsynth.exe")


DECENT_VST3 = _find_decent_vst3()
FLUID = _find_fluidsynth()

# ---------------------------------------------------------------------------
# Preset registry.  Add a new library: unzip it under <TOOLS>/pianobook/<name>/
# then add one entry here.  For ad-hoc presets you can also put a .dspreset
# path directly into the score's "preset" field.
# ---------------------------------------------------------------------------
_FF = os.path.join(PB, "FeltFog", "Felt & Fog [Free].dsbundle")
_SS = os.path.join(PB, "SoftStringSpurs", "Soft String Spurs (DS)")
_CC = os.path.join(PB, "SoloCelloSpurs", "DK Solo Cello  (DS)")
_DW = os.path.join(PB, "DustyWave", "dslib_x", "Dusty Wave v1.1.1 - Decent Sampler")


def _p(dirpath, filename, name, desc):
    return {"preset": os.path.join(dirpath, filename), "sample_dir": dirpath, "name": name, "desc": desc}


PRESETS = {
    # Felt & Fog — cinematic felt piano (7 presets = different layer combinations)
    "feltfog/hoffmann": _p(_FF, "Hoffmann Felted FREE.dspreset", "Hoffmann Felted FREE", "纯毛毡钢琴（仅 Felted Piano 层）· 口播/评测首选"),
    "feltfog/brian-eno": _p(_FF, "Brian Eno's Fav.dspreset", "Brian Eno's Fav", "钢琴 + Minimal Swarm + Resonator 氛围层"),
    "feltfog/passing-thoughts": _p(_FF, "Passing Thoughts FREE.dspreset", "Passing Thoughts FREE", "钢琴 + Minimal Swarm + Resonator 氛围层"),
    "feltfog/darkside": _p(_FF, "The Darkside FREE.dspreset", "The Darkside FREE", "钢琴 + 氛围层（偏暗）"),
    "feltfog/unheimisch": _p(_FF, "Unheimisch FREE.dspreset", "Unheimisch FREE", "钢琴 + 氛围层"),
    "feltfog/lovely-swarm": _p(_FF, "Lovely Swarm FREE.dspreset", "Lovely Swarm FREE", "纯 Minimal Swarm 氛围层（无钢琴）"),
    "feltfog/frosty-fog": _p(_FF, "Frosty Fog FREE.dspreset", "Frosty Fog FREE", "纯氛围层 Minimal Swarm + Resonator（无钢琴、慢起音）"),
    # Soft String Spurs — viola spurs (4 presets)
    "softstrings/core": _p(_SS, "SSS Core.dspreset", "SSS Core", "四层动态长音中提琴 spurs · 弦乐铺底"),
    "softstrings/harmonics": _p(_SS, "SSS Harmonics.dspreset", "SSS Harmonics", "自然泛音"),
    "softstrings/swells": _p(_SS, "SSS Swells.dspreset", "SSS Swells", "渐强弓 swell"),
    "softstrings/swells-multi": _p(_SS, "SSS Swells Multi.dspreset", "SSS Swells Multi", "多层 swell"),
    # Solo Cello Spurs — solo cello (1 preset)
    "cello/spurs": _p(_CC, "DK Solo Cello Spurs.dspreset", "DK Solo Cello Spurs", "独奏大提琴演化长音（全音阶采样；attack 1s / release 1.2s）"),
    # Dusty Wave — atmospheric pads (7 presets)
    "dusty/01-strange-fruit": _p(_DW, "01_Strange Fruit (Pad).dspreset", "01 Strange Fruit (Pad)", "Pad 3L + Pad 8R + Sub Osc Oct/Fifth"),
    "dusty/02-caveman": _p(_DW, "02_Caveman (Pad).dspreset", "02 Caveman (Pad)", "Pad 4L + Pad 3R"),
    "dusty/03-resources": _p(_DW, "03_Resources (Pad).dspreset", "03 Resources (Pad)", "Pad 1 L/R + Sub Osc Oct"),
    "dusty/04-explorer": _p(_DW, "04_Explorer (Pad).dspreset", "04 Explorer (Pad)", "Pad 6L + Pad 4R + Sub Osc Oct · 科技/探索感"),
    "dusty/05-spooky-house": _p(_DW, "05_Spooky House (Pad).dspreset", "05 Spooky House (Pad)", "Pad 2L + Pad 7R + Sub Osc Oct/Fifth"),
    "dusty/06-conclusion": _p(_DW, "06_Conclusion (Pad).dspreset", "06 Conclusion (Pad)", "Pad 3L + Pad 6R + Sub Osc Oct"),
    "dusty/07-platform": _p(_DW, "07_Platform (Keys).dspreset", "07 Platform (Keys)", "Pad 3R + Sub Osc Oct"),
}

SF2 = {
    "sf2/generaluser": {"file": "GeneralUser-GS.sf2", "name": "GeneralUser GS 2.0.3", "desc": "通用 GM · 30.8MB · 轻快干净"},
    "sf2/fluidr3": {"file": "FluidR3_GM.sf2", "name": "FluidR3_GM", "desc": "通用 GM · 141.5MB · 更饱满 · MIT"},
    "sf2/sso": {"file": "Sonatina_Symphonic_Orchestra.sf2", "name": "Sonatina Symphonic Orchestra", "desc": "交响管弦 · 471.8MB · CC 可商用"},
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _ws_path(p):
    return _expand(p) if os.path.isabs(p) else os.path.join(WS, p)


def _iter_notes(notes):
    """Normalise notes to (pitch, start_beats, dur_beats, vel).
    Accepts dict {"pitch"/"p", "start"/"t", "dur"/"d", "vel"/"v"} or [pitch, start, dur, vel]."""
    for n in notes or []:
        if isinstance(n, dict):
            p = n.get("pitch", n.get("p"))
            s = n.get("start", n.get("t", 0.0))
            d = n.get("dur", n.get("d", 1.0))
            v = n.get("vel", n.get("v", 80))
        else:
            p, s, d = n[0], n[1], n[2]
            v = n[3] if len(n) > 3 else 80
        yield int(p), float(s), float(d), int(v)


def _auto_duration(notes, bpm, tail=4.5):
    mx = 0.0
    for _p_, s, d, _v in _iter_notes(notes):
        mx = max(mx, s + d)
    return mx * 60.0 / bpm + tail


def resolve_preset(score):
    pk = score.get("preset")
    if not pk:
        raise SystemExit("score is missing 'preset' (run `bgm.py list` for aliases)")
    if isinstance(pk, dict):
        path = _ws_path(pk.get("path", ""))
        sd = _ws_path(pk.get("sample_dir") or os.path.dirname(path))
        return {"preset": path, "sample_dir": sd, "name": pk.get("name") or os.path.splitext(os.path.basename(path))[0], "desc": "custom"}
    if pk in PRESETS:
        return PRESETS[pk]
    if str(pk).lower().endswith(".dspreset"):
        path = _ws_path(pk)
        sd = _ws_path(score["sample_dir"]) if score.get("sample_dir") else os.path.dirname(path)
        return {"preset": path, "sample_dir": sd, "name": score.get("name") or os.path.splitext(os.path.basename(path))[0], "desc": "custom"}
    raise SystemExit("unknown preset alias: %s (run `bgm.py list`)" % pk)


# ---------------------------------------------------------------------------
# Audio helpers
# ---------------------------------------------------------------------------
def _write_wav16(path, audio):
    import numpy as np
    audio = np.asarray(audio, dtype=np.float32)
    if audio.ndim == 1:
        audio = np.stack([audio, audio])
    audio = audio - audio.mean(axis=1, keepdims=True)
    peak = float(np.max(np.abs(audio))) if audio.size else 0.0
    if peak < 1e-7:
        raise SystemExit("rendered audio is silent: check preset / note range / sample paths")
    audio = audio * (0.89 / peak)
    pcm = np.rint(audio.T * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setparams((2, 2, SR, len(pcm), "NONE", "not compressed"))
        w.writeframes(pcm.tobytes())
    return peak


def _loudnorm(raw_path, out_path, target=-16.0):
    ff = shutil.which("ffmpeg")
    if not ff:
        shutil.copyfile(raw_path, out_path)
        return False
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    cmd = [ff, "-y", "-loglevel", "error", "-i", raw_path,
           "-af", "loudnorm=I=%.1f:TP=-1.5:LRA=7" % target, "-ar", str(SR), out_path]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("ffmpeg loudnorm failed: " + (r.stderr or "")[-400:])
    return True


def measure_wav(path):
    """Return {'I_LUFS','TP_dBFS','LRA','duration_s','MB'} (needs ffmpeg for loudness)."""
    res = {"I_LUFS": None, "TP_dBFS": None, "LRA": None, "duration_s": None, "MB": None}
    try:
        with wave.open(path, "rb") as w:
            res["duration_s"] = round(w.getnframes() / float(w.getframerate()), 2)
    except Exception:
        pass
    if os.path.exists(path):
        res["MB"] = round(os.path.getsize(path) / 1048576.0, 2)
    ff = shutil.which("ffmpeg")
    if ff:
        p = subprocess.run([ff, "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                           capture_output=True, text=True, errors="replace")
        txt = p.stderr or ""
        mi = re.findall(r"I:\s+(-?[\d.]+)\s+LUFS", txt)
        mt = re.findall(r"Peak:\s+(-?[\d.]+)\s+dBFS", txt)
        ml = re.findall(r"LRA:\s+(-?[\d.]+)\s+LU", txt)
        if mi:
            res["I_LUFS"] = float(mi[-1])
        if mt:
            res["TP_dBFS"] = float(mt[-1])
        if ml:
            res["LRA"] = float(ml[-1])
    return res


def _energy_timeline(path, win_s=2.0):
    """RMS(dBFS) per window, to verify there are no dead gaps."""
    import numpy as np
    try:
        with wave.open(path, "rb") as w:
            sr = w.getframerate(); ch = w.getnchannels(); n = w.getnframes()
            a = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float32) / 32768.0
    except Exception:
        return []
    a = a.reshape(-1, ch).mean(axis=1)
    win = int(sr * win_s)
    out = []
    for i in range(0, len(a), win):
        seg = a[i:i + win]
        rms = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
        out.append(round(20 * np.log10(rms), 1) if rms > 1e-9 else -120.0)
    return out


# ---------------------------------------------------------------------------
# Engine A: Pianobook / Decent Sampler VST3 (via pedalboard)
# ---------------------------------------------------------------------------
def render_decent(score, out_path, target):
    import numpy as np
    from pedalboard import load_plugin
    import ds_state
    import ds_build

    info = resolve_preset(score)
    if not os.path.exists(info["preset"]):
        raise SystemExit("preset file not found: %s (install the Pianobook pack, see references/setup.md)" % info["preset"])
    if not os.path.exists(DECENT_VST3):
        raise SystemExit("Decent Sampler VST3 not found: %s (run install.ps1 / see references/setup.md)" % DECENT_VST3)

    bpm = float(score.get("bpm", 90))
    events = []
    for p, s, d, v in _iter_notes(score.get("notes")):
        t0 = s * 60.0 / bpm
        t1 = (s + d) * 60.0 / bpm
        events.append((bytes([0x90, max(0, min(127, p)), max(1, min(127, v))]), round(t0, 5)))
        events.append((bytes([0x80, max(0, min(127, p)), 0]), round(t1, 5)))
    if not events:
        raise SystemExit("score.notes is empty")
    events.sort(key=lambda x: x[1])
    duration = float(score.get("duration") or _auto_duration(score["notes"], bpm))

    t_start = time.time()
    init_t = float(os.environ.get("AI_BGM_DS_INIT_TIMEOUT", "20"))
    plugin = load_plugin(DECENT_VST3, initialization_timeout=init_t)
    print("[bgm] VST3 loaded %.1fs" % (time.time() - t_start), flush=True)

    text = open(info["preset"], encoding="utf-8").read()
    state = ds_build.build_full_state(plugin.raw_state, text, info["sample_dir"], info["name"])
    plugin.raw_state = state
    print("[bgm] preset state set (%.1fKB) -> %s" % (len(state) / 1024.0, info["name"]), flush=True)

    t0 = time.time()
    while time.time() - t0 < 20:
        try:
            if "<sample" in ds_state.inner_xml(plugin.raw_state):
                break
        except Exception:
            pass
        time.sleep(0.1)

    probe_on = [(bytes([0x90, n, 64]), 0.0) for n in range(36, 85, 4)]
    probe_off = [(bytes([0x80, n, 0]), 0.35) for n in range(36, 85, 4)]
    t0 = time.time()
    ready = False
    while time.time() - t0 < 90:
        try:
            a = plugin(probe_on + probe_off, duration=0.7, sample_rate=SR, num_channels=2, buffer_size=512)
            if float(np.max(np.abs(a))) > 1e-4:
                ready = True
                break
        except Exception as e:
            print("[bgm] probe err:", repr(e)[:160], flush=True)
        time.sleep(0.4)
    if not ready:
        raise SystemExit("samples did not produce sound within 90s: check preset files / sample paths")
    print("[bgm] samples ready after %.1fs | rendering %d events, %.1fs @ %.0f BPM" % (time.time() - t0, len(events), duration, bpm), flush=True)

    try:
        plugin([(bytes([0xB0, 123, 0]), 0.0)], duration=1.0, sample_rate=SR, num_channels=2, buffer_size=512)
    except Exception:
        pass
    time.sleep(0.2)

    t0 = time.time()
    audio = plugin(events, duration=duration, sample_rate=SR, num_channels=2, buffer_size=512)
    print("[bgm] rendered %.1fs audio in %.1fs" % (audio.shape[1] / float(SR), time.time() - t0), flush=True)

    tmp_root = os.path.join(TOOLS, "tmp")
    os.makedirs(tmp_root, exist_ok=True)
    tmpdir = tempfile.mkdtemp(prefix="aibgm_", dir=tmp_root)
    try:
        raw = os.path.join(tmpdir, "raw.wav")
        peak = _write_wav16(raw, audio)
        used_ff = _loudnorm(raw, out_path, target)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
    return {"engine": "decent", "preset": info["name"], "bpm": bpm, "duration": duration, "raw_peak": round(peak, 5), "loudnorm": used_ff}


# ---------------------------------------------------------------------------
# Engine B: SF2 / FluidSynth
# ---------------------------------------------------------------------------
def render_sf2(score, out_path, target):
    import pretty_midi

    alias = score.get("preset", "sf2/generaluser")
    if alias not in SF2:
        raise SystemExit("unknown sf2 preset: %s (available: %s)" % (alias, ", ".join(SF2)))
    sf2 = os.path.join(SF2_DIR, SF2[alias]["file"])
    if not os.path.exists(sf2):
        raise SystemExit("SoundFont not found: %s (run install.ps1 / see references/setup.md)" % sf2)
    fluid = _find_fluidsynth()
    if not fluid or (not os.path.exists(fluid) and not shutil.which(fluid)):
        raise SystemExit("FluidSynth not found (run install.ps1 / see references/setup.md)")

    bpm = float(score.get("bpm", 100))
    tracks = score.get("tracks")
    if not tracks:
        tracks = [{"program": int(score.get("program", 0)), "drum": bool(score.get("drum", False)),
                   "notes": score.get("notes") or []}]
    pm = pretty_midi.PrettyMIDI(initial_tempo=bpm)
    for i, tr in enumerate(tracks):
        inst = pretty_midi.Instrument(program=int(tr.get("program", 0)),
                                      is_drum=bool(tr.get("drum", False)),
                                      name=tr.get("name") or ("track%d" % i))
        for p, s, d, v in _iter_notes(tr.get("notes")):
            st = s * 60.0 / bpm
            en = (s + d) * 60.0 / bpm
            inst.notes.append(pretty_midi.Note(velocity=max(1, min(127, int(v))), pitch=int(p),
                                               start=st, end=max(en, st + 0.02)))
        pm.instruments.append(inst)

    # Note: FluidSynth cannot open output files under Windows %TEMP%, so keep temp files in TOOLS/tmp
    tmp_root = os.path.join(TOOLS, "tmp")
    os.makedirs(tmp_root, exist_ok=True)
    tmpdir = tempfile.mkdtemp(prefix="aibgm_sf2_", dir=tmp_root)
    try:
        mid = os.path.join(tmpdir, "score.mid")
        raw = os.path.join(tmpdir, "raw.wav")
        pm.write(mid)
        t0 = time.time()
        r = subprocess.run([fluid, "-ni", "-F", raw, "-r", "44100", "-g", "0.8", sf2, mid],
                           capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(raw):
            raise SystemExit("FluidSynth render failed: " + ((r.stderr or r.stdout or "")[-400:]))
        print("[bgm] FluidSynth rendered in %.1fs" % (time.time() - t0), flush=True)
        used_ff = _loudnorm(raw, out_path, target)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
    return {"engine": "sf2", "preset": SF2[alias]["name"], "bpm": bpm, "loudnorm": used_ff}


# ---------------------------------------------------------------------------
# Subcommands
# ---------------------------------------------------------------------------
def cmd_list(_args):
    print("AI_BGM_HOME: %s" % HOME_DIR)
    print("TOOLS      : %s" % TOOLS)
    print("WORKSPACE  : %s" % WS)
    print("OUT_DIR    : %s\n" % OUT_DIR)
    print("== Pianobook / Decent Sampler presets (engine: decent) ==")
    cur = None
    for k, v in PRESETS.items():
        grp = k.split("/")[0]
        if grp != cur:
            cur = grp
            print("  [%s]" % grp)
        print("    %-28s %-30s %s" % (k, v["name"], v["desc"]))
    print("\n== SF2 / FluidSynth banks (engine: sf2) ==")
    for k, v in SF2.items():
        print("    %-20s %-30s %s" % (k, v["name"], v["desc"]))
    print("\nOutput dir (default): %s" % OUT_DIR)


def cmd_doctor(_args):
    print("AI_BGM_HOME: %s" % HOME_DIR)
    print("TOOLS      : %s" % TOOLS)
    print("WORKSPACE  : %s" % WS)

    missing_mods = []
    print("\n== Python dependencies (%s) ==" % PYLIBS)
    for mod in ("numpy", "pedalboard", "pretty_midi"):
        try:
            __import__(mod)
            print("  [OK  ] %s" % mod)
        except Exception as e:
            missing_mods.append(mod)
            print("  [MISS] %s (%s)" % (mod, repr(e)[:80]))

    ff = shutil.which("ffmpeg")
    print("\n== External tools ==")
    print("  [%s] ffmpeg %s" % ("OK  " if ff else "WARN", ff or "(not found: rendering still works, loudness normalisation is skipped)"))

    have_vst = os.path.exists(DECENT_VST3)
    preset_hits = [k for k, v in PRESETS.items() if os.path.exists(v["preset"])]
    print("\n== Engine A: Pianobook / Decent Sampler ==")
    print("  [%s] Decent Sampler VST3: %s" % ("OK  " if have_vst else "MISS", DECENT_VST3))
    print("  presets ready: %d / %d" % (len(preset_hits), len(PRESETS)))
    if len(preset_hits) < len(PRESETS):
        miss_groups = sorted(set(k.split("/")[0] for k in PRESETS if k not in preset_hits))
        print("  missing pack groups: %s  (Pianobook packs are free but need a pianobook.co.uk login; see references/setup.md)" % ", ".join(miss_groups))

    fluid_ok = bool(shutil.which(FLUID) or os.path.exists(FLUID))
    sf2_hits = [k for k, v in SF2.items() if os.path.exists(os.path.join(SF2_DIR, v["file"]))]
    print("\n== Engine B: SF2 / FluidSynth ==")
    print("  [%s] FluidSynth: %s" % ("OK  " if fluid_ok else "MISS", FLUID))
    print("  SF2 banks ready: %d / %d" % (len(sf2_hits), len(SF2)))

    engine_a = have_vst and len(preset_hits) > 0
    engine_b = fluid_ok and len(sf2_hits) > 0
    healthy = (not missing_mods) and (engine_a or engine_b)
    print("\nengine A ready: %s | engine B ready: %s" % (engine_a, engine_b))
    if healthy and engine_a and engine_b:
        print("RESULT: ALL OK")
    elif healthy:
        print("RESULT: OK (partial: only %s is ready)" % ("engine A" if engine_a else "engine B"))
    else:
        print("RESULT: NOT READY  (run install.ps1 or follow references/setup.md)")
    return 0 if healthy else 1


def cmd_qa(args):
    for p in args.wav:
        r = measure_wav(p)
        print(json.dumps({"file": p, **r}, ensure_ascii=False))
    return 0


def cmd_render(args):
    score = json.load(open(args.score, encoding="utf-8-sig"))
    engine = args.engine or score.get("engine") or ("sf2" if str(score.get("preset", "")).startswith("sf2/") else "decent")
    target = args.loudness if args.loudness is not None else float(score.get("loudness", -16.0))

    if args.out:
        out_path = _ws_path(args.out)
    elif score.get("out"):
        out_path = _ws_path(score["out"])
    else:
        os.makedirs(OUT_DIR, exist_ok=True)
        out_path = os.path.join(OUT_DIR, os.path.splitext(os.path.basename(args.score))[0] + ".wav")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)

    t0 = time.time()
    if engine in ("decent", "pianobook", "ds"):
        meta = render_decent(score, out_path, target)
    elif engine == "sf2":
        meta = render_sf2(score, out_path, target)
    else:
        raise SystemExit("unknown engine: %s (use decent / sf2)" % engine)

    qa = measure_wav(out_path)
    qa["energy_2s_dBFS"] = _energy_timeline(out_path, 2.0)
    result = {"ok": True, "out": out_path, "elapsed_s": round(time.time() - t0, 1), **meta, **qa}
    print(json.dumps(result, ensure_ascii=False))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="ai-bgm: headless offline BGM rendering (Pianobook/DecentSampler + SF2/FluidSynth)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="list presets / SF2 banks")
    sub.add_parser("doctor", help="check environment & assets")

    qa = sub.add_parser("qa", help="measure WAV files")
    qa.add_argument("wav", nargs="+")

    rd = sub.add_parser("render", help="render score.json -> WAV")
    rd.add_argument("score")
    rd.add_argument("--out", default=None, help="output WAV path (default: outputs/bgm/<score stem>.wav)")
    rd.add_argument("--engine", default=None, choices=["decent", "sf2"], help="override score.engine")
    rd.add_argument("--loudness", type=float, default=None, help="target integrated loudness LUFS (default: score.loudness or -16)")

    args = ap.parse_args(argv)
    if args.cmd == "list":
        return cmd_list(args)
    if args.cmd == "doctor":
        return cmd_doctor(args)
    if args.cmd == "qa":
        return cmd_qa(args)
    if args.cmd == "render":
        return cmd_render(args)
    return 1


if __name__ == "__main__":
    sys.exit(main())
