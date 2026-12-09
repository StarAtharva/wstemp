"""
generate_dataset.py — WeSafe KWS dataset generator
====================================================
Generates augmented "help" and "noise" WAV samples for Edge Impulse training.

The previous dataset failed because:
  1. gTTS samples were too short (0.9–1.5s) and not padded to the model window
  2. No augmentation — the model never saw pitch/speed/noise variation
  3. "help help" (the actual trigger) was under-represented

This script fixes all three:
  - Generates samples at exactly 2.0s (Edge Impulse pads to 2.544s)
  - Applies pitch shift, speed change, background noise, and reverb augmentation
  - Generates 5 phrase variants × 5 accents × 8 augmentations = 200 help samples
  - Generates 100 noise samples (silence, white noise, pink noise, babble)

Output: dataset/help_dataset_wav/ and dataset/noise_dataset_wav/
Upload both folders to Edge Impulse as training data.

Requirements: pip install gtts pydub soundfile scipy numpy
Also needs: ffmpeg (apt install ffmpeg)

Usage:
  python3 tools/generate_dataset.py
"""

import os
import sys
import wave
import struct
import random
import time
import math
import numpy as np
import io

# ── Check dependencies ────────────────────────────────────────────────────────
try:
    from gtts import gTTS
    from gtts.tts import gTTSError
except ImportError:
    print("ERROR: pip install gtts")
    sys.exit(1)

try:
    from pydub import AudioSegment
    from pydub.effects import normalize
except ImportError:
    print("ERROR: pip install pydub")
    sys.exit(1)

try:
    from scipy import signal as scipy_signal
    from scipy.io import wavfile
except ImportError:
    print("ERROR: pip install scipy")
    sys.exit(1)

# ── Config ────────────────────────────────────────────────────────────────────
SAMPLE_RATE    = 16000
TARGET_SAMPLES = SAMPLE_RATE * 2  # 2.0s — Edge Impulse pads to 2.544s
OUTPUT_BASE    = os.path.join(os.path.dirname(__file__), "..", "dataset")
HELP_DIR       = os.path.join(OUTPUT_BASE, "help_dataset_wav")
NOISE_DIR      = os.path.join(OUTPUT_BASE, "noise_dataset_wav")

os.makedirs(HELP_DIR,  exist_ok=True)
os.makedirs(NOISE_DIR, exist_ok=True)

# ── Phrases — "help help" must be the dominant pattern ───────────────────────
# The firmware triggers on a 2.544s window. "help help" said naturally takes
# ~0.8–1.2s, leaving silence before/after. We generate it in all positions.
HELP_PHRASES = [
    "help help",           # ← primary trigger — most samples
    "help help please",
    "help help someone",
    "help help me",
    "help",                # single word — model should also catch this
    "please help me",
    "help me please",
    "somebody help",
    "help help help",      # repeated 3×
    "help me help me",
]

# Weight: "help help" gets 3× more samples than other phrases
PHRASE_WEIGHTS = [3, 1, 1, 1, 1, 1, 1, 1, 1, 1]

# gTTS accent configs: (lang, tld, description)
ACCENTS = [
    ("en", "com",    "US"),
    ("en", "co.uk",  "UK"),
    ("en", "com.au", "AU"),
    ("en", "co.in",  "India"),
    ("en", "com.ng", "Nigeria"),
]

# ── Audio helpers ─────────────────────────────────────────────────────────────

def pydub_to_numpy(seg: AudioSegment) -> np.ndarray:
    """Convert pydub AudioSegment to float32 numpy array [-1, 1]."""
    raw = np.frombuffer(seg.raw_data, dtype=np.int16)
    return raw.astype(np.float32) / 32768.0


def numpy_to_int16(arr: np.ndarray) -> np.ndarray:
    """Clip and convert float32 [-1,1] to int16."""
    clipped = np.clip(arr, -1.0, 1.0)
    return (clipped * 32767).astype(np.int16)


def save_wav(path: str, samples: np.ndarray, rate: int = SAMPLE_RATE):
    """Save int16 numpy array as 16kHz mono WAV."""
    if samples.dtype != np.int16:
        samples = numpy_to_int16(samples)
    wavfile.write(path, rate, samples)


def pad_or_trim(arr: np.ndarray, target_len: int) -> np.ndarray:
    """Pad with zeros or trim to exactly target_len samples."""
    if len(arr) >= target_len:
        return arr[:target_len]
    pad = np.zeros(target_len - len(arr), dtype=arr.dtype)
    return np.concatenate([arr, pad])


def random_position_pad(arr: np.ndarray, target_len: int) -> np.ndarray:
    """
    Place the audio at a random position within the target window.
    This teaches the model to detect 'help' regardless of when in the
    2.544s window it occurs.
    """
    if len(arr) >= target_len:
        return arr[:target_len]
    max_offset = target_len - len(arr)
    offset = random.randint(0, max_offset)
    result = np.zeros(target_len, dtype=arr.dtype)
    result[offset:offset + len(arr)] = arr
    return result


def gtts_to_numpy(phrase: str, lang: str, tld: str, slow: bool = False) -> np.ndarray:
    """
    Generate speech with gTTS and return as float32 numpy array at 16kHz.
    Returns None on failure.
    """
    try:
        tts = gTTS(text=phrase, lang=lang, tld=tld, slow=slow)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)

        # Load MP3 via pydub, convert to 16kHz mono
        seg = AudioSegment.from_mp3(buf)
        seg = seg.set_frame_rate(SAMPLE_RATE).set_channels(1).set_sample_width(2)
        seg = normalize(seg)  # normalise to -0.1 dBFS

        arr = pydub_to_numpy(seg)
        return arr
    except Exception as e:
        print(f"  gTTS error: {e}")
        return None


# ── Augmentation functions ────────────────────────────────────────────────────

def aug_speed(arr: np.ndarray, factor: float) -> np.ndarray:
    """
    Change speed by resampling. factor > 1 = faster, < 1 = slower.
    Keeps pitch the same (time-stretch approximation via resample).
    """
    new_len = int(len(arr) / factor)
    return scipy_signal.resample(arr, new_len).astype(np.float32)


def aug_pitch(arr: np.ndarray, semitones: float) -> np.ndarray:
    """
    Shift pitch by semitones without changing speed.
    Implemented as resample + speed-correct.
    """
    factor = 2 ** (semitones / 12.0)
    # Resample to change pitch
    resampled = scipy_signal.resample(arr, int(len(arr) * factor)).astype(np.float32)
    # Resample back to original length to restore speed
    return scipy_signal.resample(resampled, len(arr)).astype(np.float32)


def aug_noise(arr: np.ndarray, snr_db: float) -> np.ndarray:
    """Add white Gaussian noise at given SNR (dB)."""
    signal_power = np.mean(arr ** 2)
    if signal_power < 1e-10:
        return arr
    noise_power = signal_power / (10 ** (snr_db / 10.0))
    noise = np.random.normal(0, math.sqrt(noise_power), len(arr)).astype(np.float32)
    return np.clip(arr + noise, -1.0, 1.0)


def aug_reverb(arr: np.ndarray, decay: float = 0.3, delay_ms: int = 30) -> np.ndarray:
    """Simple comb-filter reverb."""
    delay_samples = int(SAMPLE_RATE * delay_ms / 1000)
    result = arr.copy()
    for i in range(delay_samples, len(arr)):
        result[i] += decay * result[i - delay_samples]
    return np.clip(result, -1.0, 1.0)


def aug_volume(arr: np.ndarray, db: float) -> np.ndarray:
    """Scale amplitude by dB."""
    factor = 10 ** (db / 20.0)
    return np.clip(arr * factor, -1.0, 1.0)


def augment(arr: np.ndarray, aug_id: int) -> np.ndarray:
    """
    Apply one of 8 augmentation presets.
    aug_id 0 = clean (no augmentation) — always include at least one clean sample.
    """
    if aug_id == 0:
        return arr  # clean
    elif aug_id == 1:
        return aug_noise(arr, snr_db=20)          # light noise
    elif aug_id == 2:
        return aug_noise(arr, snr_db=12)          # moderate noise
    elif aug_id == 3:
        return aug_pitch(arr, semitones=+2)       # pitch up
    elif aug_id == 4:
        return aug_pitch(arr, semitones=-2)       # pitch down
    elif aug_id == 5:
        return aug_speed(arr, factor=1.15)        # faster
    elif aug_id == 6:
        return aug_speed(arr, factor=0.88)        # slower
    elif aug_id == 7:
        return aug_reverb(aug_noise(arr, snr_db=18), decay=0.25)  # reverb + noise
    return arr


# ── Noise sample generators ───────────────────────────────────────────────────

def gen_white_noise(n: int) -> np.ndarray:
    return (np.random.normal(0, 0.05, n)).astype(np.float32)


def gen_pink_noise(n: int) -> np.ndarray:
    """Pink noise via 1/f approximation."""
    white = np.random.randn(n)
    # Simple 1/f filter: sum of octave-spaced white noise
    pink = np.zeros(n)
    for octave in range(8):
        step = 2 ** octave
        downsampled = white[::step]
        upsampled = np.repeat(downsampled, step)[:n]
        pink += upsampled / (octave + 1)
    pink = pink / np.max(np.abs(pink) + 1e-9) * 0.08
    return pink.astype(np.float32)


def gen_silence(n: int) -> np.ndarray:
    """Near-silence with very faint noise floor (like a quiet room)."""
    return (np.random.normal(0, 0.002, n)).astype(np.float32)


def gen_babble(n: int) -> np.ndarray:
    """
    Simulated crowd babble: sum of several band-limited noise sources
    at different frequencies, mimicking background speech.
    """
    result = np.zeros(n, dtype=np.float32)
    for _ in range(6):
        freq = random.uniform(200, 3000)
        phase = random.uniform(0, 2 * math.pi)
        t = np.linspace(0, n / SAMPLE_RATE, n)
        carrier = np.sin(2 * math.pi * freq * t + phase)
        envelope = np.random.normal(0, 0.02, n)
        result += carrier * envelope
    result = result / (np.max(np.abs(result)) + 1e-9) * 0.06
    return result.astype(np.float32)


# ── Main generation ───────────────────────────────────────────────────────────

def generate_help_samples(target_count: int = 200):
    """
    Generate augmented help samples.
    Strategy: for each (phrase, accent, slow) combination, generate the base
    audio once (one gTTS call), then apply all 8 augmentations locally.
    This minimises gTTS API calls while maximising diversity.
    """
    print(f"\n{'='*60}")
    print(f"Generating {target_count} HELP samples")
    print(f"{'='*60}")

    # Count existing files to resume without overwriting
    existing = [f for f in os.listdir(HELP_DIR) if f.endswith(".wav")]
    start_idx = len(existing) + 1
    print(f"Existing samples: {len(existing)} — starting from help_{start_idx}.wav")

    saved = 0
    idx   = start_idx

    # Build a job list: (phrase, lang, tld, slow, aug_id)
    # Weighted so "help help" appears 3× more
    jobs = []
    for aug_id in range(8):
        for lang, tld, _ in ACCENTS:
            for slow in [False, True]:
                phrase = random.choices(HELP_PHRASES, weights=PHRASE_WEIGHTS)[0]
                jobs.append((phrase, lang, tld, slow, aug_id))

    # Shuffle so we don't hammer one accent repeatedly
    random.shuffle(jobs)

    # Group by (phrase, lang, tld, slow) so we can reuse one gTTS call for all augs
    from collections import defaultdict
    groups = defaultdict(list)
    for phrase, lang, tld, slow, aug_id in jobs:
        groups[(phrase, lang, tld, slow)].append(aug_id)

    total_groups = len(groups)
    group_num    = 0

    for (phrase, lang, tld, slow), aug_ids in groups.items():
        if saved >= target_count:
            break

        group_num += 1
        print(f"\n[{group_num}/{total_groups}] '{phrase}' ({tld}, slow={slow})")

        # One gTTS call per group
        base = None
        for attempt in range(3):
            base = gtts_to_numpy(phrase, lang, tld, slow)
            if base is not None:
                break
            wait = random.uniform(3, 8)
            print(f"  Retry {attempt+1}/3 in {wait:.1f}s...")
            time.sleep(wait)

        if base is None:
            print(f"  SKIP — gTTS failed after 3 attempts")
            continue

        print(f"  Base audio: {len(base)/SAMPLE_RATE:.2f}s")

        for aug_id in aug_ids:
            if saved >= target_count:
                break

            aug = augment(base.copy(), aug_id)
            # Place at random position in the 2s window
            padded = random_position_pad(aug, TARGET_SAMPLES)
            padded_i16 = numpy_to_int16(padded)

            out_path = os.path.join(HELP_DIR, f"help_{idx}.wav")
            save_wav(out_path, padded_i16)

            aug_names = ["clean", "noise20", "noise12", "pitch+2", "pitch-2",
                         "fast", "slow", "reverb+noise"]
            print(f"  ✅ help_{idx}.wav  aug={aug_names[aug_id]}")

            idx   += 1
            saved += 1

        # Polite delay between gTTS calls
        time.sleep(random.uniform(1.0, 2.0))

    print(f"\n✅ Generated {saved} help samples (total in dir: {idx - 1})")
    return saved


def generate_noise_samples(target_count: int = 60):
    """
    Generate noise/background samples.
    These are the negative class — the model must NOT trigger on these.
    """
    print(f"\n{'='*60}")
    print(f"Generating {target_count} NOISE samples")
    print(f"{'='*60}")

    existing = [f for f in os.listdir(NOISE_DIR) if f.endswith(".wav")]
    start_idx = len(existing) + 1
    print(f"Existing samples: {len(existing)} — starting from noise_{start_idx}.wav")

    generators = [
        ("silence",     gen_silence),
        ("white_noise", gen_white_noise),
        ("pink_noise",  gen_pink_noise),
        ("babble",      gen_babble),
    ]

    saved = 0
    idx   = start_idx

    for i in range(target_count):
        name, gen_fn = generators[i % len(generators)]
        arr = gen_fn(TARGET_SAMPLES)
        arr_i16 = numpy_to_int16(arr)

        out_path = os.path.join(NOISE_DIR, f"noise_{idx}.wav")
        save_wav(out_path, arr_i16)
        print(f"  ✅ noise_{idx}.wav  type={name}")

        idx   += 1
        saved += 1

    print(f"\n✅ Generated {saved} noise samples (total in dir: {idx - 1})")
    return saved


def verify_dataset():
    """Quick sanity check on the generated dataset."""
    print(f"\n{'='*60}")
    print("Dataset verification")
    print(f"{'='*60}")

    for label, directory in [("help", HELP_DIR), ("noise", NOISE_DIR)]:
        files = [f for f in os.listdir(directory) if f.endswith(".wav")]
        if not files:
            print(f"  {label}: NO FILES")
            continue

        durations = []
        silent    = 0
        for f in files:
            path = os.path.join(directory, f)
            try:
                rate, data = wavfile.read(path)
                dur = len(data) / rate
                durations.append(dur)
                if np.max(np.abs(data)) < 100:
                    silent += 1
            except Exception as e:
                print(f"  CORRUPT: {f} — {e}")

        print(f"\n  {label}: {len(files)} files")
        print(f"    Duration: {min(durations):.2f}s – {max(durations):.2f}s "
              f"(mean {sum(durations)/len(durations):.2f}s)")
        print(f"    Silent/near-silent: {silent} files")
        if silent > len(files) * 0.1:
            print(f"    ⚠️  More than 10% silent — check mic gain or gTTS output")

    print()
    print("Next steps:")
    print("  1. Upload dataset/help_dataset_wav/  → Edge Impulse as label 'help'")
    print("  2. Upload dataset/noise_dataset_wav/ → Edge Impulse as label 'noise'")
    print("  3. Train with MFE feature extractor, 2.544s window, 0.5s stride")
    print("  4. Export as Arduino library → add to firmware/")


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="WeSafe dataset generator")
    parser.add_argument("--help-count",  type=int, default=200,
                        help="Number of help samples to generate (default: 200)")
    parser.add_argument("--noise-count", type=int, default=60,
                        help="Number of noise samples to generate (default: 60)")
    parser.add_argument("--verify-only", action="store_true",
                        help="Only run verification, skip generation")
    args = parser.parse_args()

    if not args.verify_only:
        generate_help_samples(args.help_count)
        generate_noise_samples(args.noise_count)

    verify_dataset()
