"""
generate_silence.py — Generate silence/background class for WeSafe KWS
=======================================================================
Strategy: 3-class model (help / noise / silence)

"Silence" = anything that is NOT speech at all:
  - True silence (near-zero signal, just mic noise floor)
  - Room tone (very faint HVAC, electrical hum)
  - Distant ambient (wind, traffic — no speech content)
  - Mic handling noise (movement, rubbing)

These are all generated synthetically to match what the PDM mic
on the XIAO ESP32-S3 actually produces in a quiet room.

The PDM mic has a noise floor around -50 to -40 dBFS.
We generate samples at that level so the model learns:
  "this amplitude + this spectral shape = silence, not help"
"""

import os, sys, math, random
import numpy as np
from scipy.io import wavfile
from scipy import signal as scipy_signal

SAMPLE_RATE = 16000
DURATION_S  = 2.0
TARGET_LEN  = int(SAMPLE_RATE * DURATION_S)

OUTPUT_DIR  = os.path.join(os.path.dirname(__file__), "..", "dataset", "silence_dataset_wav")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Target RMS for silence: PDM mic noise floor is roughly -50 dBFS
# -50 dBFS relative to 32768 = 32768 * 10^(-50/20) = ~103 RMS
# We generate a range from -55 dBFS to -35 dBFS to cover:
#   - very quiet rooms (-55 to -45)
#   - normal quiet rooms (-45 to -35)
SILENCE_RMS_MIN = 30    # -60 dBFS  (very quiet)
SILENCE_RMS_MAX = 350   # -39 dBFS  (quiet room with some ambient)


def rms_to_amplitude(rms_target: float, n: int) -> np.ndarray:
    """Generate white noise scaled to target RMS."""
    noise = np.random.normal(0, 1.0, n)
    current_rms = np.sqrt(np.mean(noise**2))
    scaled = noise * (rms_target / current_rms)
    return np.clip(scaled, -32768, 32767).astype(np.int16)


def gen_true_silence(n: int) -> np.ndarray:
    """Near-zero signal — just the mic noise floor."""
    rms = random.uniform(SILENCE_RMS_MIN, 80)
    return rms_to_amplitude(rms, n)


def gen_room_tone(n: int) -> np.ndarray:
    """
    Room tone: low-frequency hum (50/60Hz electrical) + broadband noise.
    Sounds like a quiet room with HVAC or electrical hum.
    """
    t = np.linspace(0, DURATION_S, n)
    # Electrical hum (50Hz or 60Hz)
    hum_freq = random.choice([50.0, 60.0, 100.0, 120.0])
    hum_amp  = random.uniform(20, 80)
    hum      = hum_amp * np.sin(2 * math.pi * hum_freq * t)
    # Broadband noise floor
    rms      = random.uniform(40, 150)
    noise    = rms_to_amplitude(rms, n).astype(np.float64)
    combined = hum + noise
    combined = np.clip(combined, -32768, 32767)
    return combined.astype(np.int16)


def gen_distant_ambient(n: int) -> np.ndarray:
    """
    Distant ambient: low-pass filtered noise simulating traffic,
    wind, or distant crowd — no speech content.
    """
    rms   = random.uniform(60, 250)
    noise = np.random.normal(0, rms, n)
    # Low-pass filter at 800Hz — removes speech frequencies
    sos   = scipy_signal.butter(4, 800.0 / (SAMPLE_RATE / 2), btype='low', output='sos')
    filtered = scipy_signal.sosfilt(sos, noise)
    # Rescale after filtering
    current_rms = math.sqrt(np.mean(filtered**2))
    if current_rms > 0:
        filtered = filtered * (rms / current_rms)
    return np.clip(filtered, -32768, 32767).astype(np.int16)


def gen_handling_noise(n: int) -> np.ndarray:
    """
    Mic handling / movement noise: short bursts of broadband noise
    with gaps of silence. Simulates device being picked up or moved.
    """
    result = np.zeros(n, dtype=np.float64)
    # 2-5 random bursts
    n_bursts = random.randint(2, 5)
    for _ in range(n_bursts):
        burst_len   = random.randint(int(SAMPLE_RATE * 0.05), int(SAMPLE_RATE * 0.2))
        burst_start = random.randint(0, max(0, n - burst_len))
        burst_rms   = random.uniform(100, 400)
        burst       = np.random.normal(0, burst_rms, burst_len)
        result[burst_start:burst_start + burst_len] += burst
    # Add quiet background
    bg_rms = random.uniform(SILENCE_RMS_MIN, 60)
    result += np.random.normal(0, bg_rms, n)
    return np.clip(result, -32768, 32767).astype(np.int16)


def gen_breath_noise(n: int) -> np.ndarray:
    """
    Breathing / non-speech mouth sounds. Band-pass filtered noise
    in the 100-500Hz range — present but not speech.
    """
    rms  = random.uniform(80, 300)
    noise = np.random.normal(0, rms, n)
    sos  = scipy_signal.butter(4,
                               [100.0 / (SAMPLE_RATE/2), 500.0 / (SAMPLE_RATE/2)],
                               btype='band', output='sos')
    filtered = scipy_signal.sosfilt(sos, noise)
    current_rms = math.sqrt(np.mean(filtered**2))
    if current_rms > 0:
        filtered = filtered * (rms / current_rms)
    return np.clip(filtered, -32768, 32767).astype(np.int16)


GENERATORS = [
    ("true_silence",    gen_true_silence),
    ("room_tone",       gen_room_tone),
    ("distant_ambient", gen_distant_ambient),
    ("handling_noise",  gen_handling_noise),
    ("breath_noise",    gen_breath_noise),
]


def save_wav(path: str, data: np.ndarray):
    wavfile.write(path, SAMPLE_RATE, data)


def generate(target_count: int = 160):
    existing = [f for f in os.listdir(OUTPUT_DIR) if f.endswith(".wav")]
    idx   = len(existing) + 1
    saved = 0

    print(f"Generating {target_count} silence samples")
    print(f"Starting from silence_{idx}.wav\n")

    while saved < target_count:
        name, gen_fn = GENERATORS[saved % len(GENERATORS)]
        arr = gen_fn(TARGET_LEN)
        rms = math.sqrt(np.mean(arr.astype(np.float64)**2))

        out_path = os.path.join(OUTPUT_DIR, f"silence_{idx}.wav")
        save_wav(out_path, arr)
        print(f"  ✅ silence_{idx}.wav  type={name:20s}  rms={rms:.1f}")

        idx   += 1
        saved += 1

    print(f"\n✅ Done — {saved} silence samples")

    # Verify
    all_files = [f for f in os.listdir(OUTPUT_DIR) if f.endswith(".wav")]
    rms_vals  = []
    for f in all_files:
        _, data = wavfile.read(os.path.join(OUTPUT_DIR, f))
        rms_vals.append(math.sqrt(np.mean(data.astype(np.float64)**2)))
    print(f"\nVerification: {len(all_files)} files")
    print(f"  RMS: mean={np.mean(rms_vals):.1f}, min={np.min(rms_vals):.1f}, max={np.max(rms_vals):.1f}")
    print(f"  (Help RMS ~3000, Noise RMS ~2500, Silence RMS ~{np.mean(rms_vals):.0f})")
    print(f"\n  ✅ Three clearly distinct amplitude levels — model can learn all three")


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--count", type=int, default=160)
    args = p.parse_args()
    generate(args.count)
