"""Generate an original natural soundscape for the project.

The track is a quiet forest stream at dawn: filtered water, a little wind,
leaf rustle, and sparse birdsong. It is synthesized from seeded noise and
simple chirp models; no external samples or recordings are used.

Run with the bundled Python (numpy is available there), then encode with:
ffmpeg -y -i assets/audio/ambient.wav -af "highpass=f=50,lowpass=f=11000,aecho=0.8:0.88:110|230:0.12|0.06,volume=1.25" \
  -codec:a libmp3lame -b:a 128k -ar 44100 assets/audio/ambient.mp3
"""

import wave as wavemodule
from pathlib import Path

import numpy as np

SR = 44100
LOOP_SECONDS = 72.0
XFADE_SECONDS = 2.0
N_LOOP = int(SR * LOOP_SECONDS)
N_XFADE = int(SR * XFADE_SECONDS)
N_TOTAL = N_LOOP + N_XFADE
T = np.arange(N_TOTAL, dtype=np.float64) / SR
RNG = np.random.default_rng(20261222)


def band_noise(n: int, low: float, high: float, order: float = 2.0) -> np.ndarray:
    """Noise with a smooth band-pass shape, built in the frequency domain."""
    noise = RNG.standard_normal(n).astype(np.float64)
    spectrum = np.fft.rfft(noise)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    freqs[0] = 1e-6
    mask = (1.0 / (1.0 + (low / freqs) ** (2.0 * order))) * (
        1.0 / (1.0 + (freqs / high) ** (2.0 * order))
    )
    return np.fft.irfft(spectrum * mask, n)


def normalize(values: np.ndarray, rms: float = 1.0) -> np.ndarray:
    return values / (np.sqrt(np.mean(values**2)) + 1e-12) * rms


def pan_gains(pan: float) -> tuple[float, float]:
    """Equal-power pan; 0 is hard left, 1 is hard right."""
    return float(np.sqrt(1.0 - pan)), float(np.sqrt(pan))


def water_channel() -> np.ndarray:
    low = normalize(band_noise(N_TOTAL, 90, 700, 2.0), 0.60)
    mid = normalize(band_noise(N_TOTAL, 450, 4200, 2.0), 0.46)
    high = normalize(band_noise(N_TOTAL, 1600, 7500, 2.0), 0.16)
    slow = 0.72 + 0.15 * np.sin(2 * np.pi * 0.071 * T + 0.3) + 0.06 * np.sin(
        2 * np.pi * 0.237 * T + 1.7
    )
    gurgle = 0.55 + 0.45 * np.sin(
        2 * np.pi * 4.7 * T + 0.9 * np.sin(2 * np.pi * 0.19 * T + 0.4)
    )
    return normalize(low + mid + high * 0.20 * gurgle, 1.0) * slow


def wind_channel() -> np.ndarray:
    base = normalize(band_noise(N_TOTAL, 25, 260, 1.6), 1.0)
    swell = 0.55 + 0.30 * np.sin(2 * np.pi * 0.031 * T + 1.2) + 0.15 * np.sin(
        2 * np.pi * 0.077 * T + 0.4
    )
    return base * swell


def leaves_channel() -> np.ndarray:
    base = normalize(band_noise(N_TOTAL, 1800, 9000, 2.0), 1.0)
    gust = (0.50 + 0.50 * np.sin(2 * np.pi * 0.087 * T + 0.7)) ** 4
    return base * gust


LEFT = np.zeros(N_TOTAL, dtype=np.float64)
RIGHT = np.zeros(N_TOTAL, dtype=np.float64)

# Water, wind and leaf layers, decorrelated between channels.
LEFT += water_channel() * 0.24 + wind_channel() * 0.13 + leaves_channel() * 0.04
RIGHT += water_channel() * 0.24 + wind_channel() * 0.13 + leaves_channel() * 0.04


def add_syllable(
    start: float,
    f0: float,
    f1: float,
    duration: float,
    amplitude: float,
    pan: float,
    warble: float = 0.0,
    harmonics: tuple[float, float, float] = (1.0, 0.22, 0.08),
) -> None:
    """Add one short frequency-swept bird syllable."""
    index = int(round(start * SR))
    length = int(round(duration * SR))
    if length <= 0 or index < 0 or index + length > N_TOTAL:
        return
    local = np.arange(length, dtype=np.float64) / SR
    u = local / duration
    curve = f0 + (f1 - f0) * (u**1.15)
    if warble:
        curve *= 1.0 + warble * np.sin(2 * np.pi * 14.0 * local + 0.4)
    phase = 2 * np.pi * np.cumsum(curve) / SR
    envelope = np.sin(np.pi * u) ** 1.35
    wave = (
        harmonics[0] * np.sin(phase)
        + harmonics[1] * np.sin(2.0 * phase + 0.4)
        + harmonics[2] * np.sin(3.0 * phase + 0.9)
    ) * (envelope * amplitude)
    left_gain, right_gain = pan_gains(pan)
    LEFT[index : index + length] += wave * left_gain
    RIGHT[index : index + length] += wave * right_gain


def add_bird_call(
    start: float,
    f0: float,
    f1: float,
    duration: float,
    amplitude: float,
    pan: float,
    warble: float = 0.0,
    harmonics: tuple[float, float, float] = (1.0, 0.22, 0.08),
) -> None:
    """A close bird call plus two soft forest reflections."""
    add_syllable(start, f0, f1, duration, amplitude, pan, warble, harmonics)
    add_syllable(
        start + 0.115,
        f0,
        f1,
        duration,
        amplitude * 0.18,
        1.0 - pan,
        warble,
        harmonics,
    )
    add_syllable(
        start + 0.235,
        f0,
        f1,
        duration,
        amplitude * 0.08,
        pan * 0.9,
        warble,
        harmonics,
    )


def bird_event(start: float, kind: int, pan: float, detune: float) -> None:
    if kind == 0:  # three bright, rising sparrow notes
        for i in range(3):
            add_bird_call(start + i * 0.14, 3400 * detune, 4700 * detune, 0.085, 0.125, pan)
    elif kind == 1:  # one long, gentle whistle
        add_bird_call(start, 2700 * detune, 3500 * detune, 0.36, 0.095, pan, 0.010)
    elif kind == 2:  # two falling notes
        for i in range(2):
            add_bird_call(start + i * 0.16, 4300 * detune, 3200 * detune, 0.11, 0.080, pan)
    elif kind == 3:  # a distant cuckoo-like two-note call
        for i in range(2):
            add_bird_call(
                start + i * 0.38,
                650 * detune,
                580 * detune,
                0.28,
                0.050,
                pan,
                harmonics=(1.0, 0.15, 0.05),
            )
    else:  # a quick warbler phrase
        for i in range(4):
            add_bird_call(start + i * 0.075, 3200 * detune, 3900 * detune, 0.06, 0.065, pan, 0.02)


# Sparse, irregular calls: enough to feel alive, never a choir.
bird_starts = np.sort(RNG.uniform(3.0, LOOP_SECONDS - 4.0, 18))
for start in bird_starts:
    kind = int(RNG.choice(5, p=[0.30, 0.24, 0.20, 0.10, 0.16]))
    bird_event(
        float(start),
        kind,
        float(RNG.uniform(0.24, 0.76)),
        float(RNG.uniform(0.96, 1.04)),
    )

# A very light band-limit and a soft echo are applied by the ffmpeg step.
LEFT -= np.mean(LEFT)
RIGHT -= np.mean(RIGHT)
peak = max(float(np.max(np.abs(LEFT))), float(np.max(np.abs(RIGHT))))
LEFT = LEFT / peak * 0.82
RIGHT = RIGHT / peak * 0.82

# Crossfade the first two seconds with the generated two-second tail so the
# 72-second file loops without a fade to silence.
blend = np.linspace(0.0, 1.0, N_XFADE, endpoint=False)
output_left = LEFT[:N_LOOP].copy()
output_right = RIGHT[:N_LOOP].copy()
output_left[:N_XFADE] = LEFT[N_LOOP : N_LOOP + N_XFADE] * (1.0 - blend) + LEFT[:N_XFADE] * blend
output_right[:N_XFADE] = RIGHT[N_LOOP : N_LOOP + N_XFADE] * (1.0 - blend) + RIGHT[:N_XFADE] * blend

output = np.stack([output_left, output_right], axis=1)
output = (np.clip(output, -1.0, 1.0) * 32767).astype(np.int16)
path = Path(__file__).resolve().parents[1] / "assets" / "audio" / "ambient.wav"
path.parent.mkdir(parents=True, exist_ok=True)
with wavemodule.open(str(path), "wb") as wav:
    wav.setnchannels(2)
    wav.setsampwidth(2)
    wav.setframerate(SR)
    wav.writeframes(output.tobytes())
print(f"wrote {path} ({LOOP_SECONDS:.0f}s loop + {XFADE_SECONDS:.0f}s tail, peak {peak:.4f})")
