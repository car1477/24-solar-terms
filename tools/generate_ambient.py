"""Generate an original, copyright-free ambient bed for the project.

The track is a slow D-major pad with a low tonic drone, sparse glass-like
bells, and a little filtered air. It is synthesized from sine waves and
seeded noise; no external samples or recordings are used.

Run with the bundled Python (numpy is available there), then encode with:
ffmpeg -y -i assets/audio/ambient.wav -af "aecho=0.8:0.9:180|360:0.22|0.12" \
  -codec:a libmp3lame -b:a 128k -ar 44100 assets/audio/ambient.mp3
"""

import wave as wavemodule
from pathlib import Path

import numpy as np

SR = 44100
DURATION = 72.0
N = int(SR * DURATION)
T = np.arange(N, dtype=np.float64) / SR
RNG = np.random.default_rng(20261222)

LEFT = np.zeros(N, dtype=np.float64)
RIGHT = np.zeros(N, dtype=np.float64)


def lowpass(values: np.ndarray, alpha: float) -> np.ndarray:
    out = np.empty_like(values)
    state = 0.0
    for i, value in enumerate(values):
        state += alpha * (value - state)
        out[i] = state
    return out


CHORDS = [
    # Dadd9: D3 F#3 A3 E4
    (0.0, [146.83, 185.00, 220.00, 329.63]),
    # Bm7: B2 D3 F#3 A3
    (18.0, [123.47, 146.83, 185.00, 220.00]),
    # Gmaj7: G2 B2 D3 F#3
    (36.0, [98.00, 123.47, 146.83, 185.00]),
    # A6sus: A2 E3 F#3 B3
    (54.0, [110.00, 164.81, 185.00, 246.94]),
]

for start, freqs in CHORDS:
    envelope = np.interp(
        T,
        [start, start + 3.0, start + 17.0, start + 20.0],
        [0.0, 1.0, 1.0, 0.0],
        left=0.0,
        right=0.0,
    )
    for index, freq in enumerate(freqs):
        vibrato = 1.0 + 0.0018 * np.sin(
            2 * np.pi * (0.07 + 0.013 * index) * T + index
        )
        wave = (
            np.sin(2 * np.pi * freq * T + 0.4 * index)
            + 0.20 * np.sin(2 * np.pi * freq * 2 * T + 0.2 * index)
            + 0.05 * np.sin(2 * np.pi * freq * 3 * T + 0.1 * index)
        ) * (0.040 * envelope * vibrato)
        pan = 0.42 + 0.12 * (index % 2)
        LEFT += wave * np.sqrt(1 - pan)
        RIGHT += wave * np.sqrt(pan)

# Very low tonic drone, with a slow swell.
drone = np.sin(2 * np.pi * 73.42 * T) * (
    0.020 + 0.006 * np.sin(2 * np.pi * 0.035 * T)
)
LEFT += drone * 0.52
RIGHT += drone * 0.48

# A sparse bell every three seconds: D5, A4, E5, F#4, B4, C#5, E4, A4.
bell_notes = [587.33, 440.00, 659.25, 369.99, 493.88, 554.37, 329.63, 440.00]
for second in range(0, int(DURATION), 3):
    freq = bell_notes[(second // 3) % len(bell_notes)]
    local = np.maximum(T - second, 0.0)
    envelope = np.where(
        T >= second,
        (1 - np.exp(-local / 0.018)) * np.exp(-local / 2.2),
        0.0,
    )
    wave = (
        np.sin(2 * np.pi * freq * T)
        + 0.30 * np.sin(2 * np.pi * freq * 2.0 * T + 0.5)
        + 0.10 * np.sin(2 * np.pi * freq * 3.01 * T + 0.9)
    ) * (0.020 * envelope)
    pan = 0.35 if (second // 3) % 2 else 0.65
    LEFT += wave * np.sqrt(1 - pan)
    RIGHT += wave * np.sqrt(pan)

# Filtered air, decorrelated between channels.
air_left = lowpass(RNG.standard_normal(N), 0.0025)
air_right = lowpass(RNG.standard_normal(N), 0.0025)
LEFT += air_left / (np.max(np.abs(air_left)) + 1e-9) * 0.008
RIGHT += air_right / (np.max(np.abs(air_right)) + 1e-9) * 0.008

# Global fade in/out; the chord crossfades already prevent hard boundaries.
FADE = 1.5
global_envelope = np.ones(N)
fade_samples = int(FADE * SR)
global_envelope[:fade_samples] = np.linspace(0, 1, fade_samples) ** 2
global_envelope[-fade_samples:] = np.linspace(1, 0, fade_samples) ** 2
LEFT *= global_envelope
RIGHT *= global_envelope

peak = max(np.max(np.abs(LEFT)), np.max(np.abs(RIGHT)))
LEFT = LEFT / peak * 0.80
RIGHT = RIGHT / peak * 0.80

output = np.stack([LEFT, RIGHT], axis=1)
output = (output * 32767).astype(np.int16)
path = Path(__file__).resolve().parents[1] / "assets" / "audio" / "ambient.wav"
path.parent.mkdir(parents=True, exist_ok=True)
with wavemodule.open(str(path), "wb") as wav:
    wav.setnchannels(2)
    wav.setsampwidth(2)
    wav.setframerate(SR)
    wav.writeframes(output.tobytes())
print(f"wrote {path} ({DURATION:.0f}s, peak {peak:.4f})")
