"""Portable Classical Chamber Music + Soft Cotton-Paper Brushing Audio Composer."""
import json
import math
import wave
import numpy as np

SR = 44100


def load_wav_mono(path: str) -> np.ndarray:
    with wave.open(path, "rb") as w:
        arr = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        if w.getnchannels() == 2:
            arr = arr.reshape(-1, 2).mean(axis=1)
        return arr


def save_wav_stereo(path: str, L: np.ndarray, R: np.ndarray) -> None:
    L = np.clip(L, -0.95, 0.95)
    R = np.clip(R, -0.95, 0.95)
    inter = np.empty(len(L) * 2, dtype=np.int16)
    inter[0::2] = (L * 32767).astype(np.int16)
    inter[1::2] = (R * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(inter.tobytes())


def lowpass_fft(x: np.ndarray, cutoff_hz: float) -> np.ndarray:
    n = len(x)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    h = 1.0 / np.sqrt(1.0 + (freqs / cutoff_hz) ** 6)
    return np.fft.irfft(spec * h, n=n).astype(np.float32)


def bandpass_fft(x: np.ndarray, lo_hz: float, hi_hz: float) -> np.ndarray:
    n = len(x)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    h = (1.0 - 1.0 / np.sqrt(1.0 + (freqs / max(lo_hz, 1.0)) ** 4)) / np.sqrt(1.0 + (freqs / hi_hz) ** 6)
    return np.fft.irfft(spec * h, n=n).astype(np.float32)


def add_stereo(L, R, sl, sr, t_sec: float, gain: float = 1.0) -> None:
    i0 = int(t_sec * SR)
    if i0 < 0 or i0 >= len(L):
        return
    i1 = min(len(L), i0 + len(sl))
    k = i1 - i0
    L[i0:i1] += sl[:k] * gain
    R[i0:i1] += sr[:k] * gain


def midi_hz(m: float) -> float:
    return 440.0 * (2.0 ** ((m - 69) / 12.0))


def synth_piano(midi: float, dur: float, vel: float = 1.0) -> np.ndarray:
    f0 = midi_hz(midi)
    n = int((dur + 0.65) * SR)
    t = np.arange(n, dtype=np.float32) / SR
    att = 1.0 - np.exp(-t / 0.020)
    rel = np.exp(-np.maximum(0.0, t - dur) * 5.0)
    env = att * np.exp(-t * 1.4) * rel
    sig = (
        np.sin(2 * math.pi * f0 * t)
        + 0.40 * np.sin(2 * math.pi * f0 * 2.001 * t) * np.exp(-t * 1.9)
        + 0.16 * np.sin(2 * math.pi * f0 * 3.003 * t) * np.exp(-t * 3.3)
        + 0.06 * np.sin(2 * math.pi * f0 * 4.006 * t) * np.exp(-t * 5.0)
    )
    return (sig * env * vel * 0.135).astype(np.float32)


def synth_string(midi: float, dur: float, vel: float = 1.0, vib_hz: float = 5.0, is_cello: bool = False) -> np.ndarray:
    f0 = midi_hz(midi)
    pad = 0.42
    n = int((dur + pad) * SR)
    t = np.arange(n, dtype=np.float32) / SR
    att_s = 0.22 if is_cello else 0.17
    att = np.minimum(1.0, t / att_s)
    att = att * att * (3 - 2 * att)
    rel = np.clip((dur + pad - t) / (pad * 0.85), 0.0, 1.0)
    rel = rel * rel * (3 - 2 * rel)
    env = att * rel
    vib = 0.003 * np.clip((t - 0.18) / 0.35, 0, 1) * np.sin(2 * math.pi * vib_hz * t)
    sig = np.zeros(n, dtype=np.float32)
    hw = [1.0, 0.50, 0.28, 0.14, 0.06] if is_cello else [1.0, 0.42, 0.20, 0.09]
    for di, dt in enumerate([-0.0026, 0.0, 0.0029]):
        ph = 2 * math.pi * np.cumsum(f0 * (1 + dt) * (1 + vib)) / SR + di * 1.7
        v = np.zeros(n, dtype=np.float32)
        for hi, w in enumerate(hw, 1):
            v += w * np.sin(ph * hi)
        sig += v / 3.0
    return (sig * env * vel * (0.12 if is_cello else 0.088)).astype(np.float32)


def sfx_paper_brush(dur: float = 0.40, pitch: float = 1.0, seed: int = 1) -> np.ndarray:
    """Velvety soft cotton-paper brushing ('沙沙声') — strictly ZERO harsh clicks or pops."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False).astype(np.float32)
    w = rng.normal(0, 1, n).astype(np.float32)
    pink = np.cumsum(w)
    pink /= np.std(pink) + 1e-6
    filt = bandpass_fft(w * 0.42 + pink * 0.58, 300.0 * pitch, 1320.0 * pitch)
    filt /= np.max(np.abs(filt)) + 1e-6
    u = t / dur
    env = (np.sin(math.pi * np.clip(u, 0, 1)) ** 1.7) * (1.0 - 0.32 * u)
    return (filt * env * (0.84 + 0.16 * np.sin(2 * math.pi * 3.6 * t + seed)) * 0.20).astype(np.float32)


def chamber_reverb(L: np.ndarray, R: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    wl = np.zeros_like(L)
    wr = np.zeros_like(R)
    taps = [(0.039, 0.17, 0.10), (0.072, 0.11, 0.15), (0.121, 0.12, 0.08), (0.184, 0.08, 0.10), (0.265, 0.06, 0.05)]
    for ds, gl, gr in taps:
        d = int(ds * SR)
        if d < len(L):
            wl[d:] += L[:-d] * gl + R[:-d] * gr * 0.42
            wr[d:] += R[:-d] * gr + L[:-d] * gl * 0.42
    wl = lowpass_fft(wl, 2100.0)
    wr = lowpass_fft(wr, 2100.0)
    return L + wl * 0.62, R + wr * 0.62


def compose_classical_mix(timeline_path: str, out_wav_path: str, mood: str = "d_minor_intrigue") -> None:
    """Compose Baroque/Classical chamber strings + grand piano + soft paper brushing + ducked VO."""
    tl = json.load(open(timeline_path, encoding="utf-8"))
    total_dur = tl["total_duration"] + 0.5
    N = int(total_dur * SR)
    bgm_l = np.zeros(N, dtype=np.float32)
    bgm_r = np.zeros(N, dtype=np.float32)

    if mood == "d_minor_intrigue":
        bpm = 86.0
        prog = [
            (38, [50, 53, 57], [(0.0, 62, 1.5), (1.5, 65, 0.5), (2.0, 69, 2.0)]),
            (41, [53, 57, 60], [(0.0, 67, 1.5), (1.5, 65, 0.5), (2.0, 64, 2.0)]),
            (46, [53, 58, 62], [(0.0, 65, 1.0), (1.0, 69, 1.0), (2.0, 70, 2.0)]),
            (45, [52, 57, 61], [(0.0, 69, 1.5), (1.5, 67, 0.5), (2.0, 64, 2.0)]),
            (43, [50, 55, 58], [(0.0, 67, 1.5), (1.5, 70, 0.5), (2.0, 74, 2.0)]),
            (38, [50, 53, 57], [(0.0, 72, 1.0), (1.0, 69, 1.0), (2.0, 65, 2.0)]),
            (46, [53, 58, 62], [(0.0, 67, 1.5), (1.5, 65, 0.5), (2.0, 64, 2.0)]),
            (45, [52, 57, 61], [(0.0, 64, 2.0), (2.0, 61, 2.0)]),
        ]
    else:
        bpm = 88.0
        prog = [
            (48, [55, 60, 63], [(0.0, 67, 1.5), (1.5, 72, 0.5), (2.0, 75, 2.0)]),
            (43, [55, 59, 62], [(0.0, 74, 1.5), (1.5, 72, 0.5), (2.0, 71, 2.0)]),
            (44, [56, 60, 63], [(0.0, 72, 1.0), (1.0, 75, 1.0), (2.0, 77, 2.0)]),
            (46, [55, 58, 62], [(0.0, 75, 1.5), (1.5, 74, 0.5), (2.0, 70, 2.0)]),
            (51, [55, 58, 63], [(0.0, 70, 1.5), (1.5, 75, 0.5), (2.0, 79, 2.0)]),
            (48, [55, 60, 63], [(0.0, 77, 1.5), (1.5, 75, 0.5), (2.0, 72, 2.0)]),
            (41, [53, 56, 60], [(0.0, 74, 1.0), (1.0, 72, 1.0), (2.0, 71, 2.0)]),
            (43, [55, 59, 62], [(0.0, 71, 2.0), (2.0, 67, 2.0)]),
        ]

    beat_s = 60.0 / bpm
    bar_s = beat_s * 4.0
    n_bars = int(total_dur / bar_s) + 1

    for b in range(n_bars):
        tb = b * bar_s
        if tb >= total_dur - 0.6:
            break
        bass_m, ch_ms, mel = prog[b % len(prog)]
        cel = synth_string(bass_m, bar_s * 0.96, vel=0.90, vib_hz=4.5, is_cello=True)
        add_stereo(bgm_l, bgm_r, cel * 0.64, cel * 0.44, tb, 1.0)
        for ci, cm in enumerate(ch_ms):
            va = synth_string(cm, bar_s * 0.94, vel=0.40, vib_hz=4.8, is_cello=True)
            pan = 0.40 + ci * 0.12
            add_stereo(bgm_l, bgm_r, va * (1 - pan), va * pan, tb + ci * 0.04, 1.0)
        arp = [bass_m + 12, ch_ms[0], ch_ms[1], ch_ms[2], ch_ms[1], ch_ms[2], ch_ms[0] + 12, ch_ms[1]]
        for si, pm in enumerate(arp):
            tn = tb + si * beat_s * 0.5
            if tn >= total_dur - 0.5:
                break
            vel = 0.78 if si % 4 == 0 else (0.58 if si % 2 == 0 else 0.45)
            pn = synth_piano(pm, beat_s * 0.95, vel=vel)
            pp = 0.35 + 0.30 * np.clip((pm - 48) / 28.0, 0, 1)
            add_stereo(bgm_l, bgm_r, pn * (1 - pp), pn * pp, tn, 1.0)
        if (b % 2 == 0) or (b % 8 in (4, 5)):
            for moff, mm, mdur in mel:
                tm = tb + moff * beat_s
                if tm >= total_dur - 0.6:
                    break
                vn = synth_string(mm, mdur * beat_s * 0.92, vel=0.58, vib_hz=5.3, is_cello=False)
                add_stereo(bgm_l, bgm_r, vn * 0.70, vn * 0.38, tm, 1.0)

    bgm_l, bgm_r = chamber_reverb(bgm_l, bgm_r)
    bgm_l = lowpass_fft(bgm_l, 4000.0)
    bgm_r = lowpass_fft(bgm_r, 4000.0)
    fi = min(int(0.6 * SR), N)
    fo = min(int(2.0 * SR), N)
    bgm_l[:fi] *= np.linspace(0, 1, fi, dtype=np.float32) ** 1.5
    bgm_r[:fi] *= np.linspace(0, 1, fi, dtype=np.float32) ** 1.5
    bgm_l[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32) ** 1.6
    bgm_r[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32) ** 1.6

    sfx_l = np.zeros(N, dtype=np.float32)
    sfx_r = np.zeros(N, dtype=np.float32)
    for si, sc in enumerate(tl["scenes"]):
        ts = sc["start"]
        p1 = sfx_paper_brush(0.42, pitch=0.92 + (si % 3) * 0.08, seed=100 + si * 7)
        pan = 0.42 if si % 2 == 0 else 0.58
        add_stereo(sfx_l, sfx_r, p1 * (1 - pan * 0.38), p1 * (0.62 + pan * 0.38), max(0.05, ts + 0.04), 0.72)
        if sc["duration"] > 6.5:
            p2 = sfx_paper_brush(0.32, pitch=1.06, seed=500 + si * 11)
            add_stereo(sfx_l, sfx_r, p2 * 0.55, p2 * 0.62, ts + sc["duration"] * 0.48, 0.44)

    vo = np.zeros(N, dtype=np.float32)
    duck = np.ones(N, dtype=np.float32)
    for cap in tl["captions"]:
        seg = load_wav_mono(cap["wav"])
        s0 = int(cap["start"] * SR)
        s1 = min(N, s0 + len(seg))
        vo[s0:s1] += seg[: s1 - s0] * 1.12
        d0 = max(0, s0 - int(0.14 * SR))
        d1 = min(N, s1 + int(0.18 * SR))
        duck[d0:d1] = np.minimum(duck[d0:d1], 0.44)
    ds = np.clip(lowpass_fft(duck, 4.5), 0.40, 1.0)

    L = bgm_l * ds * 0.68 + sfx_l + vo
    R = bgm_r * ds * 0.68 + sfx_r + vo
    peak = max(float(np.max(np.abs(L))), float(np.max(np.abs(R))), 1e-6)
    if peak > 0.90:
        L = np.tanh(L / peak * 1.08) * 0.90
        R = np.tanh(R / peak * 1.08) * 0.90
    save_wav_stereo(out_wav_path, L, R)
    print(f"Composed classical+paper-brush mix: {out_wav_path} ({total_dur:.2f}s, peak={peak:.2f})")
