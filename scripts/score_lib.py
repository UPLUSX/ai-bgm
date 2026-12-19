# -*- coding: utf-8 -*-
"""ai-bgm 编曲小工具：用 Python 快速拼 `notes` 列表（再 json.dump 成 score.json）。

所有时间单位都是「拍」(beats)，渲染时按 score.bpm 换算成秒。
用法示例：
    from score_lib import note, chord_arpeggio, sustain, melody, merge
    notes = merge(
        sustain([45, 52, 57, 60], 0, 8, 70),                 # Am 长音铺 8 拍
        melody([(64, 4), (60, 2), (62, 2)], start_beat=0),   # 旋律
    )
    json.dump({"engine": "decent", "preset": "cello/spurs", "bpm": 72,
               "duration": 30, "notes": notes}, open("score.json", "w"), ensure_ascii=False)
"""
import json


def note(pitch, start, dur, vel=80):
    """单个音符；start/dur 以拍为单位。"""
    return {"pitch": int(pitch), "start": float(start), "dur": float(dur), "vel": int(vel)}


def sustain(pitches, start_beat, dur_beats, vel=70):
    """一组长音（和弦铺底），每个音同一时刻起、同一时长。"""
    return [note(p, start_beat, dur_beats, vel) for p in pitches]


def chord_arpeggio(tones, pattern, start_beat=0.0, step=0.5, dur=2.4, vel=56, accent=None, bars=4.0):
    """分解和弦：tones 是升序 MIDI 音高列表，pattern 是每 step 拍取 tones 的下标序列（可循环）。
    accent 是与 pattern 等长的力度偏移，例如 [4,0,2,0,6,0,2,0]。"""
    out = []
    n = int(round(bars / step))
    for i in range(n):
        idx = pattern[i % len(pattern)]
        if 0 <= idx < len(tones):
            v = vel + (accent[i % len(accent)] if accent else 0)
            out.append(note(tones[idx], start_beat + i * step, dur, v))
    return out


def melody(seq, start_beat=0.0):
    """把 [(pitch, dur_beats[, vel]), ...] 顺序铺成旋律。"""
    out, t = [], float(start_beat)
    for item in seq:
        p, d = item[0], item[1]
        v = item[2] if len(item) > 2 else 84
        out.append(note(p, t, d, v))
        t += d
    return out


def merge(*parts):
    """把多个 notes 列表拼平。"""
    out = []
    for part in parts:
        out.extend(part)
    return out


def save(score, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(score, f, ensure_ascii=False, indent=1)
    return path
