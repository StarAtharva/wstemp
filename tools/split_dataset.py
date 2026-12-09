"""
split_dataset.py — Rebuild train/test split after adding new samples
Run this after record_real_samples.py adds new files.
"""
import os, shutil, random
random.seed(42)

BASE = os.path.join(os.path.dirname(__file__), "..", "dataset")

labels = {
    "help":    os.path.join(BASE, "help_dataset_wav"),
    "noise":   os.path.join(BASE, "noise_dataset_wav"),
    "silence": os.path.join(BASE, "silence_dataset_wav"),
}

print("Rebuilding train/test split (80/20)...")
total = 0
for label, src in labels.items():
    files = sorted([f for f in os.listdir(src) if f.endswith(".wav")])
    random.shuffle(files)
    n_train = int(len(files) * 0.8)
    for split, flist in [("train", files[:n_train]), ("test", files[n_train:])]:
        dst = os.path.join(BASE, split, label)
        os.makedirs(dst, exist_ok=True)
        for f in os.listdir(dst): os.remove(os.path.join(dst, f))
        for f in flist: shutil.copy2(os.path.join(src, f), os.path.join(dst, f))
    print(f"  {label:8s}: total={len(files):4d}  train={n_train:4d}  test={len(files)-n_train:3d}")
    total += len(files)

print(f"\n  Total: {total} samples")
print("\nUpload train/ and test/ folders to Edge Impulse, then retrain.")
