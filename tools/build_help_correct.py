"""
build_help_correct.py — Build the correct help dataset
=======================================================

WHY EVERYTHING FAILED BEFORE:
  The Edge Impulse model uses run_classifier_continuous.
  It classifies every new 636ms slice using a 2.544s sliding window.
  
  When you say "help help" (takes ~1.0s in real life), the window sees:
  
  Time →  0    0.6   1.27  1.9   2.54s
  Step 1: [....][....][....][HELP]   <- help just arriving
  Step 2: [....][....][HELP][HELP]   <- KEY: help in slices 2,3
  Step 3: [....][HELP][HELP][....]   <- KEY: help in slices 1,2
  Step 4: [HELP][HELP][....][....]   <- help leaving
  
  Steps 2 and 3 are the ONLY moments where the model can trigger.
  
  ALL previous training samples had help at offset 0 (start of window).
  That means the model was trained on Step 4 patterns only.
  But in real life, Step 2 and 3 are what actually occur.
  
  The model was trained on the WRONG position.

THE FIX:
  Generate "help help" placed at EXACTLY the positions the sliding
  window will see it:
  - Offset 0.00s: slices [0,1] have speech  (step 4 pattern)
  - Offset 0.64s: slices [1,2] have speech  (step 3 pattern) <- KEY
  - Offset 1.27s: slices [2,3] have speech  (step 2 pattern) <- KEY
  
  Equal number of samples at each offset.
  Only "help help" — no other phrases.
  5 accents × 2 speeds × 3 offsets × 8 augmentations = 240 base samples
  Target: 800 total samples.

LABEL: "help"
TRIGGER PHRASE: "help help" ONLY — two words, nothing else.
"""

import os, sys, io, time, random, math, shutil
import numpy as np
from scipy.io import wavfile

try:
    from gtts import gTTS
    from gtts.tts import gTTSError
    from pydub import AudioSegment
    from pydub.effects import normalize
except ImportError:
    print("pip install gtts pydub"); sys.exit(1)

try:
    from scipy import signal as scipy_signal
except ImportError:
    print("pip install scipy"); sys.exit(1)

# ── Constants ─────────────────────────────────────────────────────────────────
SR          = 16000
WINDOW_LEN  = SR * 2          # 2.0s training window (EI pads to 2.544s)
SLICE_SIZE  = 10176           # EI_CLASSIFIER_SLICE_SIZE = 40704/4

# The three offsets where "help help" must be placed
# These match exactly what run_classifier_continuous sees
OFFSETS_SAMPLES = [
    0,           # slices [0,1] — step 4 pattern
    SLICE_SIZE,  # slices [1,2] — step 3 pattern (KEY)
    SLICE_SIZE*2 # slices [2,3] — step 2 pattern (KEY)
]

ACCENTS = [
    ("en", "com",    "US"),
    ("en", "co.uk",  "UK"),
    ("en", "com.au", "AU"),
    ("en", "co.in",  "India"),
    ("en", "com.ng", "Nigeria"),
]

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "dataset", "help_dataset_wav")

# ── Audio helpers ─────────────────────────────────────────────────────────────

def fetch_gtts(lang, tld, slow):
    """Fetch 'help help' from gTTS, return float32 array at 16kHz."""
    try:
        tts = gTTS(text="help help", lang=lang, tld=tld, slow=slow)
        buf = io.BytesIO()
        tts.write_to_fp(buf); buf.seek(0)
        seg = AudioSegment.from_mp3(buf)
        seg = seg.set_frame_rate(SR).set_channels(1).set_sample_width(2)
        seg = normalize(seg)
        arr = np.frombuffer(seg.raw_data, dtype=np.int16).astype(np.float32) / 32768.0
        return arr
    except Exception as e:
        print(f"    gTTS error: {e}"); return None


def place_at_offset(clip: np.ndarray, offset: int, window: int) -> np.ndarray:
    """
    Place clip starting at offset within a window of length window.
    Fills the rest with near-silence (mic noise floor).
    """
    result = np.random.normal(0, 0.001, window).astype(np.float32)
    end = min(offset + len(clip), window)
    clip_end = end - offset
    result[offset:end] = clip[:clip_end]
    return result


def to_int16(arr):
    return np.clip(arr * 32767, -32768, 32767).astype(np.int16)


def verify(arr_int16, offset_samples):
    """Check that the expected slices contain speech."""
    full = np.concatenate([arr_int16,
                           np.zeros(max(0, 40704-len(arr_int16)), dtype=np.int16)])
    speech = []
    for s in range(4):
        chunk = full[s*SLICE_SIZE:(s+1)*SLICE_SIZE]
        if np.sqrt(np.mean(chunk.astype(np.float32)**2)) > 300:
            speech.append(s)
    bar = ''.join(['█' if s in speech else '░' for s in range(4)])
    return bar, speech


# ── Augmentations ─────────────────────────────────────────────────────────────

def aug_noise(a, snr):
    p = np.mean(a**2)
    if p < 1e-10: return a
    n = np.random.normal(0, math.sqrt(p / 10**(snr/10)), len(a)).astype(np.float32)
    return np.clip(a + n, -1, 1)

def aug_pitch(a, st):
    f = 2**(st/12)
    r = scipy_signal.resample(a, int(len(a)*f)).astype(np.float32)
    return scipy_signal.resample(r, len(a)).astype(np.float32)

def aug_speed(a, factor):
    # Resample then pad/trim back to original length
    r = scipy_signal.resample(a, int(len(a)/factor)).astype(np.float32)
    if len(r) >= len(a): return r[:len(a)]
    return np.concatenate([r, np.zeros(len(a)-len(r), dtype=np.float32)])

def aug_reverb(a, decay=0.2, delay_ms=20):
    d = int(SR * delay_ms / 1000)
    r = a.copy()
    for i in range(d, len(r)): r[i] += decay * r[i-d]
    return np.clip(r, -1, 1)

AUGS = [
    ("clean",     lambda a: a),
    ("noise_22",  lambda a: aug_noise(a, 22)),
    ("noise_15",  lambda a: aug_noise(a, 15)),
    ("pitch_p2",  lambda a: aug_pitch(a, +2)),
    ("pitch_m2",  lambda a: aug_pitch(a, -2)),
    ("faster",    lambda a: aug_speed(a, 1.15)),
    ("slower",    lambda a: aug_speed(a, 0.85)),
    ("reverb",    lambda a: aug_reverb(aug_noise(a, 20))),
]

# ── Main ──────────────────────────────────────────────────────────────────────

def build(target=800):
    # Wipe existing help dataset
    if os.path.exists(OUTPUT_DIR):
        old = [f for f in os.listdir(OUTPUT_DIR) if f.endswith(".wav")]
        print(f"Removing {len(old)} old help samples...")
        for f in old: os.remove(os.path.join(OUTPUT_DIR, f))
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print(f"\n{'='*60}")
    print(f"Building CORRECT help dataset")
    print(f"Phrase: 'help help' ONLY")
    offsets_str = [f"{o/SR:.2f}s" for o in OFFSETS_SAMPLES]
    print(f"Offsets: {offsets_str}")
    print(f"Target: {target} samples")
    print(f"{'='*60}\n")

    idx   = 1
    saved = 0

    # Build job list: accent × slow × offset
    # Each job fetches ONE gTTS clip and generates 3 offsets × 8 augs = 24 samples
    jobs = []
    for lang, tld, name in ACCENTS:
        for slow in [False, True]:
            jobs.append((lang, tld, name, slow))

    # Repeat jobs until we have enough
    all_jobs = []
    while len(all_jobs) * len(OFFSETS_SAMPLES) * len(AUGS) < target:
        random.shuffle(jobs)
        all_jobs.extend(jobs)

    random.shuffle(all_jobs)

    group = 0
    for lang, tld, accent, slow in all_jobs:
        if saved >= target: break

        group += 1
        print(f"\n[{group}] {accent} slow={slow}")

        # Fetch base clip
        clip = None
        for attempt in range(3):
            clip = fetch_gtts(lang, tld, slow)
            if clip is not None: break
            wait = random.uniform(3, 7)
            print(f"  retry {attempt+1}/3 in {wait:.0f}s..."); time.sleep(wait)

        if clip is None:
            print("  SKIP"); continue

        clip_len_s = len(clip) / SR
        print(f"  clip: {clip_len_s:.2f}s")

        # Generate samples at each offset × each augmentation
        for offset in OFFSETS_SAMPLES:
            if saved >= target: break

            # Place clip at this offset in the 2s window
            window = place_at_offset(clip, offset, WINDOW_LEN)

            for aug_name, aug_fn in AUGS:
                if saved >= target: break

                # Apply augmentation to the CLIP portion only, then re-place
                # This ensures augmentation doesn't shift the position
                aug_clip = aug_fn(clip.copy())
                # Trim/pad aug_clip to same length as original clip
                if len(aug_clip) > len(clip):
                    aug_clip = aug_clip[:len(clip)]
                elif len(aug_clip) < len(clip):
                    aug_clip = np.concatenate([aug_clip,
                                               np.zeros(len(clip)-len(aug_clip),
                                                        dtype=np.float32)])

                final_window = place_at_offset(aug_clip, offset, WINDOW_LEN)
                out = to_int16(final_window)

                bar, speech_slices = verify(out, offset)
                path = os.path.join(OUTPUT_DIR, f"help_{idx}.wav")
                wavfile.write(path, SR, out)

                offset_s = offset / SR
                print(f"  ✅ help_{idx}.wav  offset={offset_s:.2f}s  [{bar}]  aug={aug_name}")
                idx   += 1
                saved += 1

        time.sleep(random.uniform(0.8, 1.5))

    print(f"\n{'='*60}")
    print(f"Generated {saved} help samples")
    print(f"\nOffset distribution (should be ~equal thirds):")
    files = sorted([f for f in os.listdir(OUTPUT_DIR) if f.endswith(".wav")])
    offset_counts = {0: 0, 1: 0, 2: 0}
    for f in files:
        _, data = wavfile.read(os.path.join(OUTPUT_DIR, f))
        full = np.concatenate([data, np.zeros(max(0,40704-len(data)), dtype=np.int16)])
        # Find which slice has highest RMS = where speech starts
        rms = [np.sqrt(np.mean(full[s*SLICE_SIZE:(s+1)*SLICE_SIZE].astype(np.float32)**2))
               for s in range(4)]
        first_speech = next((i for i,r in enumerate(rms) if r > 300), -1)
        if first_speech in offset_counts:
            offset_counts[first_speech] += 1
    for k,v in offset_counts.items():
        print(f"  Speech starts in slice {k} (offset {k*SLICE_SIZE/SR:.2f}s): {v} samples")


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--count", type=int, default=800)
    args = p.parse_args()
    build(args.count)
