"""
trim_noise.py — Trim noise dataset to balance with help class
=============================================================
Reduces noise from 1200 → 500 samples (matching help ~426)
while keeping diversity: 62 samples per word × 8 words = 496 samples.

Run this ONLY if auto-balance in Edge Impulse doesn't fix the bias.
"""

import os, shutil, random
from scipy.io import wavfile

random.seed(42)

BASE      = os.path.join(os.path.dirname(__file__), "..", "dataset")
NOISE_DIR = os.path.join(BASE, "noise_dataset_wav")
TARGET    = 500   # target total noise samples
WORDS     = ["yes", "no", "stop", "go", "up", "down", "left", "right"]
PER_WORD  = TARGET // len(WORDS)  # 62 per word

SRC_BASE  = "/tmp/speech_commands/mini_speech_commands"

print(f"Rebuilding noise dataset: {TARGET} samples ({PER_WORD} per word)")
print(f"Words: {', '.join(WORDS)}\n")

# Clear existing
old = [f for f in os.listdir(NOISE_DIR) if f.endswith(".wav")]
print(f"Removing {len(old)} existing noise samples...")
for f in old: os.remove(os.path.join(NOISE_DIR, f))

import numpy as np

def pad_random(data, target=32000):
    if len(data) >= target: return data[:target]
    offset = random.randint(0, target - len(data))
    result = np.zeros(target, dtype=data.dtype)
    result[offset:offset+len(data)] = data
    return result

idx = 1
total = 0
for word in WORDS:
    src_dir = os.path.join(SRC_BASE, word)
    files   = [f for f in os.listdir(src_dir) if f.endswith(".wav")]
    random.shuffle(files)
    files   = files[:PER_WORD]

    for fname in files:
        rate, data = wavfile.read(os.path.join(src_dir, fname))
        padded = pad_random(data)
        wavfile.write(os.path.join(NOISE_DIR, f"noise_{idx}.wav"), 16000, padded)
        idx += 1; total += 1

    print(f"  {word:6s}: {len(files)} samples")

print(f"\n✅ Noise dataset: {total} samples")

# Rebuild train/test split
print("\nRebuilding train/test split...")
for label in ["help", "noise", "silence"]:
    src = os.path.join(BASE, f"{label}_dataset_wav")
    files = sorted([f for f in os.listdir(src) if f.endswith(".wav")])
    random.shuffle(files)
    n_train = int(len(files) * 0.8)
    for split, flist in [("train", files[:n_train]), ("test", files[n_train:])]:
        dst = os.path.join(BASE, split, label)
        os.makedirs(dst, exist_ok=True)
        for f in os.listdir(dst): os.remove(os.path.join(dst, f))
        for f in flist: shutil.copy2(os.path.join(src, f), os.path.join(dst, f))
    print(f"  {label:8s}: train={n_train}, test={len(files)-n_train}")

print("\nFinal balance:")
for label in ["help", "noise", "silence"]:
    n = len([f for f in os.listdir(os.path.join(BASE, f"{label}_dataset_wav")) if f.endswith(".wav")])
    pct = n / (426 + total + 160) * 100
    print(f"  {label:8s}: {n:4d} ({pct:.0f}%)")
