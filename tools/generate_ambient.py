"""Generate an original guzheng/xiao instrumental for the project.

The track is a slow D-pentatonic instrumental: a Karplus-Strong guzheng
melody, soft low arpeggios, a D/A drone, and a few breathy xiao notes.
It is synthesized from seeded noise and simple physical models; no external
samples or recordings are used.

Run with the bundled Python (numpy is available there), then encode with:
ffmpeg -y -i assets/audio/ambient.wav -af "highpass=f=40,lowpass=f=9500,aecho=0.8:0.88:75|160|300:0.22|0.15|0.08,volume=1.15" \
  -codec:a libmp3lame -b:a 128k -ar 44100 assets/audio/ambient.mp3
"""

import wave as wavemodule
from pathlib import Path

import numpy as np

SR = 44100
LOOP_SECONDS = 72.0
N = int(SR * LOOP_SECONDS)
T = np.arange(N, dtype=np.float64) / SR
RNG = np.random.default_rng(20261222)

NOTE_FREQ = {
    "D2": 73.416,
    "A2": 110.000,
    "B2": 123.471,
    "D3": 146.832,
    "E3": 164.814,
    "F#3": 184.997,
    "A3": 220.000,
    "B3": 246.942,
    "D4": 293.665,
    "E4": 329.628,
    "F#4": 369.994,
    "A4": 440.000,
    "B4": 493.883,
    "D5": 587.330,
}

LEFT = np.zeros(N, dtype=np.float64)
RIGHT = np.zeros(N, dtype=np.float64)


def pan_gains(pan: float) -> tuple[float, float]:
    """Equal-power pan; 0 is hard left, 1 is hard right."""
    pan = float(np.clip(pan, 0.0, 1.0))
    return float(np.sqrt(1.0 - pan)), float(np.sqrt(pan))


def add_signal(signal: np.ndarray, start: float, pan: float = 0.5) -> None:
    index = int(round(start * SR))
    if index >= N:
        return
    if index < 0:
        signal = signal[-index:]
        index = 0
    length = min(len(signal), N - index)
    left_gain, right_gain = pan_gains(pan)
    LEFT[index : index + length] += signal[:length] * left_gain
    RIGHT[index : index + length] += signal[:length] * right_gain


def guzheng_note(
    freq: float,
    duration: float,
    gain: float,
    seed: int,
    decay: float = 0.9962,
    brightness: float = 0.45,
) -> np.ndarray:
    """Karplus-Strong plucked string, with a short pick transient."""
    delay = max(2, int(round(SR / freq)))
    rng = np.random.default_rng(seed)

    burst = rng.uniform(-1.0, 1.0, delay)
    # A little low-pass on the excitation gives a rounder, less "rubber band"
    # attack; a small bright component keeps the guzheng's forward pluck.
    burst = (1.0 - brightness) * burst + brightness * np.roll(burst, 1)
    burst *= 0.82

    length = int(duration * SR)
    out = np.empty(length, dtype=np.float64)
    buf = burst.astype(np.float64)

    for i in range(length):
        current = buf[i % delay]
        out[i] = current
        buf[i % delay] = decay * 0.5 * (current + buf[(i + 1) % delay])

    # Pick noise, very short and quiet, adds the "指甲触弦" edge.
    pick_len = min(length, int(0.012 * SR))
    if pick_len:
        pick = rng.standard_normal(pick_len) * np.linspace(1.0, 0.0, pick_len)
        out[:pick_len] += pick * 0.05

    attack = min(length, int(0.004 * SR))
    if attack:
        out[:attack] *= np.linspace(0.0, 1.0, attack)
    release = min(length, int(0.22 * SR))
    if release:
        out[-release:] *= np.linspace(1.0, 0.0, release)

    peak = float(np.max(np.abs(out))) + 1e-12
    return out / peak * gain


def add_xiao(note: str, start: float, duration: float, gain: float, seed: int, pan: float = 0.5) -> None:
    rng = np.random.default_rng(seed)
    length = int(duration * SR)
    t = np.arange(length, dtype=np.float64) / SR
    freq = NOTE_FREQ[note]
    vibrato = 0.0045 * np.sin(2 * np.pi * 4.1 * t + 0.4)
    phase = 2 * np.pi * freq * np.cumsum(1.0 + vibrato) / SR
    tone = (
        np.sin(phase)
        + 0.13 * np.sin(2.0 * phase + 0.3)
        + 0.035 * np.sin(3.0 * phase + 0.8)
    )
    breath = rng.standard_normal(length)
    breath = np.convolve(breath, np.ones(18) / 18.0, mode="same")
    tone = tone + breath * 0.10

    envelope = np.ones(length, dtype=np.float64)
    attack = min(length, int(0.55 * SR))
    release = min(length, int(1.35 * SR))
    if attack:
        envelope[:attack] = np.linspace(0.0, 1.0, attack) ** 0.8
    if release:
        envelope[-release:] = np.linspace(1.0, 0.0, release) ** 1.1
    tone *= envelope
    peak = float(np.max(np.abs(tone))) + 1e-12
    add_signal(tone / peak * gain, start, pan)


# Low D/A drone: quiet, slow, and deliberately uncomplicated.
drone = (
    np.sin(2 * np.pi * NOTE_FREQ["D2"] * T)
    + 0.55 * np.sin(2 * np.pi * NOTE_FREQ["A2"] * T + 0.8)
    + 0.18 * np.sin(2 * np.pi * NOTE_FREQ["D3"] * T + 0.2)
)
drone *= 0.72 + 0.20 * np.sin(2 * np.pi * 0.045 * T + 0.2)
LEFT += drone * 0.035
RIGHT += drone * 0.035

# 16 bars at 60 BPM = 64 s of music, then an 8 s natural tail.
BARS = [
    [("D4", 1), ("E4", 1), ("F#4", 1), ("A4", 1)],
    [("B4", 1.5), ("A4", 0.5), ("F#4", 1), ("E4", 1)],
    [("D4", 1), ("F#4", 1), ("A4", 1), ("B4", 1)],
    [("A4", 1.5), ("F#4", 0.5), ("E4", 1), ("D4", 1)],
    [("D4", 0.5), ("E4", 0.5), ("F#4", 1), ("A4", 1), ("B4", 1)],
    [("D5", 1.5), ("B4", 0.5), ("A4", 1), ("F#4", 1)],
    [("E4", 1), ("F#4", 1), ("A4", 1), ("B4", 1)],
    [("A4", 2), ("D4", 1), ("rest", 1)],
    [("D4", 1), ("E4", 1), ("F#4", 1), ("A4", 1)],
    [("B4", 1.5), ("A4", 0.5), ("F#4", 1), ("E4", 1)],
    [("D4", 1), ("F#4", 1), ("A4", 1), ("B4", 1)],
    [("A4", 1.5), ("F#4", 0.5), ("E4", 1), ("D4", 1)],
    [("E4", 0.5), ("F#4", 0.5), ("A4", 1), ("B4", 1), ("D5", 1)],
    [("B4", 1.5), ("A4", 0.5), ("F#4", 1), ("E4", 1)],
    [("D4", 1), ("B3", 1), ("A3", 1), ("D4", 1)],
    [("D4", 3), ("rest", 1)],
]

seed_counter = 1000
for bar_index, bar in enumerate(BARS):
    bar_start = bar_index * 4.0
    cursor = bar_start
    for note, beats in bar:
        if note != "rest":
            seed_counter += 1
            duration = 3.8 if beats >= 1 else 3.2
            tune = guzheng_note(
                NOTE_FREQ[note],
                duration,
                gain=0.22 if beats >= 1 else 0.18,
                seed=seed_counter,
                brightness=0.40 + 0.04 * (seed_counter % 3),
            )
            add_signal(tune, cursor, pan=0.50)
        cursor += beats

# Soft low arpeggios: D/A for most bars, B major colour for the middle cadence.
for bar_index in range(16):
    bar_start = bar_index * 4.0
    if 4 <= bar_index < 8:
        root, fifth = "B2", "F#3"
    else:
        root, fifth = "D3", "A3"
    seed_counter += 1
    add_signal(
        guzheng_note(NOTE_FREQ[root], 4.2, 0.12, seed_counter, decay=0.997, brightness=0.25),
        bar_start,
        pan=0.38,
    )
    seed_counter += 1
    add_signal(
        guzheng_note(NOTE_FREQ[fifth], 3.8, 0.10, seed_counter, decay=0.997, brightness=0.25),
        bar_start + 2.0,
        pan=0.62,
    )

# A handful of guzheng sweeps into the longer cadences.
for sweep_start in (16.0, 32.0, 48.0):
    for i, note in enumerate(("D4", "E4", "F#4", "A4", "B4", "D5")):
        seed_counter += 1
        add_signal(
            guzheng_note(
                NOTE_FREQ[note],
                2.8,
                0.085,
                seed_counter,
                decay=0.9955,
                brightness=0.30,
            ),
            sweep_start + i * 0.075,
            pan=0.44 + 0.02 * i,
        )

# Xiao answers in the gaps; long tones, low in the mix.
add_xiao("A4", 16.0, 4.2, 0.080, 2001, pan=0.56)
add_xiao("B4", 32.0, 4.2, 0.070, 2002, pan=0.44)
add_xiao("A4", 48.0, 4.2, 0.080, 2003, pan=0.56)
add_xiao("D5", 60.0, 4.4, 0.065, 2004, pan=0.46)

# Gentle page-turn fade; the ending resolves on the open D/A drone.
fade_in = int(0.80 * SR)
fade_out = int(4.20 * SR)
if fade_in:
    LEFT[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
    RIGHT[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
if fade_out:
    LEFT[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)
    RIGHT[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)

LEFT -= np.mean(LEFT)
RIGHT -= np.mean(RIGHT)
peak = max(float(np.max(np.abs(LEFT))), float(np.max(np.abs(RIGHT))))
LEFT = LEFT / peak * 0.86
RIGHT = RIGHT / peak * 0.86

output = np.stack([LEFT, RIGHT], axis=1)
output = (np.clip(output, -1.0, 1.0) * 32767).astype(np.int16)
path = Path(__file__).resolve().parents[1] / "assets" / "audio" / "ambient.wav"
path.parent.mkdir(parents=True, exist_ok=True)
with wavemodule.open(str(path), "wb") as wav:
    wav.setnchannels(2)
    wav.setsampwidth(2)
    wav.setframerate(SR)
    wav.writeframes(output.tobytes())
print(f"wrote {path} ({LOOP_SECONDS:.0f}s, peak {peak:.4f})")
