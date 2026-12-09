"""
build_noise_from_speech_commands.py
====================================
Replaces the synthetic gTTS noise dataset with real human voice recordings
from the Google Mini Speech Commands dataset.

Why this works:
  - Real human voices have diverse spectral characteristics
  - Different speakers, accents, microphones, room acoustics
  - The model must learn the specific phoneme pattern of "help",
    not just "gTTS voice = help, other gTTS voice = noise"

Words used as noise: yes, no, stop, go, up, down, left, right
These are all common words the device might hear that are NOT "help".

Each 1s sample is padded to 2s (random position) to match the
model window size, same as the help samples.
"""

import os, sys, shutil, random, math
import numpy as np
from scipy.io import wavfile

SAMPLE_RATE  = 16000
TARGET_LEN   = SAMPLE_RATE * 2   # 2 seconds

SRC_BASE  = "/tmp/speech_commands/mini_speech_commands"
NOISE_DIR = os.path.join(os.path.dirname(__file__), "..", "dataset", "noise_dataset_wav")
os.makedirs(NOISE_DIR, exist_ok=True)

# Words to use as noise — all common, none are "help"
NOISE_WORDS = ["yes", "no", "stop", "go", "up", "down", "left", "right"]

random.seed(42)


def pad_random(data: np.ndarray, target: int) -> np.ndarray:
    """Place 1s clip at a random position in a 2s window."""
    if len(data) >= target:
        return data[:target]
    offset = random.randint(0, target - len(data))
    result = np.zeros(target, dtype=data.dtype)
    result[offset:offset + len(data)] = data
    return result


def build(samples_per_word: int = 150):
    # Clear old noise samples
    old = [f for f in os.listdir(NOISE_DIR) if f.endswith(".wav")]
    print(f"Removing {len(old)} old noise samples...")
    for f in old:
        os.remove(os.path.join(NOISE_DIR, f))

    idx   = 1
    total = 0

    for word in NOISE_WORDS:
        src_dir = os.path.join(SRC_BASE, word)
        if not os.path.isdir(src_dir):
            print(f"  SKIP {word} — not found in {SRC_BASE}")
            continue

        files = [f for f in os.listdir(src_dir) if f.endswith(".wav")]
        random.shuffle(files)
        files = files[:samples_per_word]

        print(f"\n  {word}: using {len(files)} samples")

        for fname in files:
            src_path = os.path.join(src_dir, fname)
            rate, data = wavfile.read(src_path)

            # Resample if needed (shouldn't be necessary — all are 16kHz)
            if rate != SAMPLE_RATE:
                from scipy import signal as scipy_signal
                n_new = int(len(data) * SAMPLE_RATE / rate)
                data  = scipy_signal.resample(data, n_new).astype(np.int16)

            # Pad to 2s at random position
            padded = pad_random(data, TARGET_LEN)

            dst_path = os.path.join(NOISE_DIR, f"noise_{idx}.wav")
            wavfile.write(dst_path, SAMPLE_RATE, padded)
            idx   += 1
            total += 1

        print(f"  ✅ {len(files)} noise_{idx - len(files)}–noise_{idx-1}.wav")

    print(f"\n✅ Total noise samples: {total}")

    # Verify RMS
    files = [f for f in os.listdir(NOISE_DIR) if f.endswith(".wav")][:20]
    rms_vals = []
    for f in files:
        _, d = wavfile.read(os.path.join(NOISE_DIR, f))
        rms_vals.append(math.sqrt(np.mean(d.astype(np.float64)**2)))
    print(f"Noise RMS: mean={np.mean(rms_vals):.0f}, min={np.min(rms_vals):.0f}, max={np.max(rms_vals):.0f}")

    # Compare with help
    help_dir = os.path.join(os.path.dirname(__file__), "..", "dataset", "help_dataset_wav")
    h_files  = [f for f in os.listdir(help_dir) if f.endswith(".wav")][:20]
    h_rms    = []
    for f in h_files:
        _, d = wavfile.read(os.path.join(help_dir, f))
        h_rms.append(math.sqrt(np.mean(d.astype(np.float64)**2)))
    print(f"Help  RMS: mean={np.mean(h_rms):.0f}")
    print()
    print("These are REAL human voices — spectrally diverse.")
    print("The model must now learn phoneme patterns, not just amplitude.")


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--per-word", type=int, default=150,
                   help="Samples per word (default 150, max 1000)")
    args = p.parse_args()
    build(args.per_word)
