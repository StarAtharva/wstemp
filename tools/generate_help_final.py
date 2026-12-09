"""
generate_help_final.py — Final help dataset generation
=======================================================

ROOT CAUSE OF ALL PREVIOUS FAILURES:
  The Edge Impulse model uses a 2.544s sliding window split into 4 slices.
  'help help' spoken naturally takes ~1.0s = only 1.6 of 4 slices.
  The other 2.4 slices are silence — identical to the silence class.
  The model cannot reliably distinguish 'help help + silence' from 'silence'.

THE FIX:
  Generate help samples where speech fills ALL 4 slices of the window.
  Method: concatenate 'help help' + short gap + 'help help' = ~2.2s
  This means every slice the model sees contains help phonemes.

  Pattern A: [help help] [0.2s gap] [help help]  → fills full 2s window
  Pattern B: [help help help] repeated            → fills full 2s window
  Pattern C: [help] [0.1s] [help] [0.1s] [help] [0.1s] [help] → 4 words

  Slice distribution after this fix:
  [████] [████] [████] [████]  ← all 4 slices have speech
  vs noise:
  [████] [░░░░] [░░░░] [░░░░]  ← only 1 slice has speech

  This gives the model a CLEAR distinguishing feature.

ALSO:
  - All 5 accents, slow + fast
  - 8 augmentation variants per base clip
  - Random position jitter within the window (±100ms)
  - Target: 600 new samples (total help ~1000, matching noise ~1200)
"""

import os, sys, io, time, random, math
import numpy as np
from scipy.io import wavfile
from scipy import signal as scipy_signal

try:
    from gtts import gTTS
    from gtts.tts import gTTSError
    from pydub import AudioSegment
    from pydub.effects import normalize
except ImportError:
    print("pip install gtts pydub"); sys.exit(1)

SAMPLE_RATE = 16000
TARGET_LEN  = SAMPLE_RATE * 2   # 2.0s — Edge Impulse pads to 2.544s
SLICE_SIZE  = 10176              # EI_CLASSIFIER_SLICE_SIZE

OUTPUT_DIR  = os.path.join(os.path.dirname(__file__), "..", "dataset", "help_dataset_wav")
os.makedirs(OUTPUT_DIR, exist_ok=True)

ACCENTS = [
    ("en", "com",    "US"),
    ("en", "co.uk",  "UK"),
    ("en", "com.au", "AU"),
    ("en", "co.in",  "India"),
    ("en", "com.ng", "Nigeria"),
]

# ── Audio helpers ─────────────────────────────────────────────────────────────

def gtts_fetch(phrase, lang, tld, slow=False):
    """Fetch gTTS and return float32 numpy array at 16kHz, normalised."""
    try:
        tts = gTTS(text=phrase, lang=lang, tld=tld, slow=slow)
        buf = io.BytesIO()
        tts.write_to_fp(buf); buf.seek(0)
        seg = AudioSegment.from_mp3(buf)
        seg = seg.set_frame_rate(SAMPLE_RATE).set_channels(1).set_sample_width(2)
        seg = normalize(seg)
        raw = np.frombuffer(seg.raw_data, dtype=np.int16).astype(np.float32) / 32768.0
        return raw
    except Exception as e:
        print(f"    gTTS error: {e}"); return None


def to_int16(arr):
    return np.clip(arr * 32767, -32768, 32767).astype(np.int16)


def silence(n):
    """Near-silent gap — mic noise floor level."""
    return np.random.normal(0, 0.001, n).astype(np.float32)


def build_full_window(clip1, clip2=None, gap_ms=150):
    """
    Build a 2s window where speech fills as much of it as possible.
    
    If clip2 provided: [clip1][gap][clip2] trimmed/padded to 2s
    If only clip1:     [clip1][gap][clip1] (repeat same clip)
    
    The gap is short silence between the two 'help help' utterances.
    """
    gap = silence(int(SAMPLE_RATE * gap_ms / 1000))
    c2  = clip2 if clip2 is not None else clip1.copy()
    
    combined = np.concatenate([clip1, gap, c2])
    
    if len(combined) >= TARGET_LEN:
        # Trim — keep from start
        return combined[:TARGET_LEN]
    else:
        # Pad end with silence
        pad = silence(TARGET_LEN - len(combined))
        return np.concatenate([combined, pad])


def verify_slices(arr_int16):
    """Return how many of the 4 slices contain speech (rms > 200)."""
    full = np.concatenate([arr_int16, np.zeros(max(0, 40704-len(arr_int16)), dtype=np.int16)])
    count = 0
    for s in range(4):
        chunk = full[s*SLICE_SIZE:(s+1)*SLICE_SIZE]
        if np.sqrt(np.mean(chunk.astype(np.float32)**2)) > 200:
            count += 1
    return count


# ── Augmentation ──────────────────────────────────────────────────────────────

def aug_noise(arr, snr_db):
    sig_power = np.mean(arr**2)
    if sig_power < 1e-10: return arr
    noise_power = sig_power / (10**(snr_db/10.0))
    noise = np.random.normal(0, math.sqrt(noise_power), len(arr)).astype(np.float32)
    return np.clip(arr + noise, -1.0, 1.0)

def aug_pitch(arr, semitones):
    factor = 2**(semitones/12.0)
    resampled = scipy_signal.resample(arr, int(len(arr)*factor)).astype(np.float32)
    return scipy_signal.resample(resampled, len(arr)).astype(np.float32)

def aug_speed(arr, factor):
    return scipy_signal.resample(arr, int(len(arr)/factor)).astype(np.float32)

def aug_reverb(arr, decay=0.25, delay_ms=25):
    delay = int(SAMPLE_RATE * delay_ms / 1000)
    result = arr.copy()
    for i in range(delay, len(arr)):
        result[i] += decay * result[i-delay]
    return np.clip(result, -1.0, 1.0)

AUGMENTATIONS = [
    ("clean",        lambda a: a),
    ("noise_20db",   lambda a: aug_noise(a, 20)),
    ("noise_14db",   lambda a: aug_noise(a, 14)),
    ("pitch_up2",    lambda a: aug_pitch(a, +2)),
    ("pitch_dn2",    lambda a: aug_pitch(a, -2)),
    ("faster",       lambda a: aug_speed(a, 1.12)),
    ("slower",       lambda a: aug_speed(a, 0.88)),
    ("reverb",       lambda a: aug_reverb(aug_noise(a, 18))),
]


# ── Main ──────────────────────────────────────────────────────────────────────

def generate(target_new=600):
    existing = [f for f in os.listdir(OUTPUT_DIR) if f.endswith(".wav")]
    idx   = len(existing) + 1
    saved = 0

    print(f"{'='*60}")
    print(f"Generating {target_new} new help samples")
    print(f"Strategy: full-window 'help help + gap + help help'")
    print(f"Starting from help_{idx}.wav")
    print(f"{'='*60}\n")

    # Build job list: each accent × slow/fast × gap variation
    # We fetch 'help help' once per (accent, slow) and apply all augmentations
    jobs = []
    for lang, tld, name in ACCENTS:
        for slow in [False, True]:
            for gap_ms in [100, 150, 200, 250]:  # vary the gap between repetitions
                jobs.append((lang, tld, name, slow, gap_ms))

    random.shuffle(jobs)

    group = 0
    for lang, tld, accent_name, slow, gap_ms in jobs:
        if saved >= target_new:
            break

        group += 1
        print(f"\n[Group {group}] accent={accent_name} slow={slow} gap={gap_ms}ms")

        # Fetch base 'help help' clip
        base = None
        for attempt in range(3):
            base = gtts_fetch("help help", lang, tld, slow)
            if base is not None: break
            wait = random.uniform(3, 7)
            print(f"  Retry {attempt+1}/3 in {wait:.1f}s..."); time.sleep(wait)

        if base is None:
            print("  SKIP — gTTS failed"); continue

        # Also fetch a second variant for the second repetition
        # (slightly different pronunciation each time)
        base2 = None
        for attempt in range(2):
            base2 = gtts_fetch("help help", lang, tld, not slow)  # alternate slow/fast
            if base2 is not None: break
            time.sleep(2)
        if base2 is None:
            base2 = base  # fallback to same clip

        print(f"  Base clip: {len(base)/SAMPLE_RATE:.2f}s + {len(base2)/SAMPLE_RATE:.2f}s")

        # Build full window
        window = build_full_window(base, base2, gap_ms=gap_ms)

        # Verify slice coverage
        n_speech_slices = verify_slices(to_int16(window))
        print(f"  Speech slices: {n_speech_slices}/4  {'✅' if n_speech_slices >= 3 else '⚠️ only '+str(n_speech_slices)}")

        # Apply all augmentations
        for aug_name, aug_fn in AUGMENTATIONS:
            if saved >= target_new: break

            augmented = aug_fn(window.copy())

            # Ensure still 2s after augmentation (speed change alters length)
            if len(augmented) >= TARGET_LEN:
                augmented = augmented[:TARGET_LEN]
            else:
                pad = silence(TARGET_LEN - len(augmented))
                augmented = np.concatenate([augmented, pad])

            out = to_int16(augmented)
            path = os.path.join(OUTPUT_DIR, f"help_{idx}.wav")
            wavfile.write(path, SAMPLE_RATE, out)

            print(f"  ✅ help_{idx}.wav  aug={aug_name}")
            idx   += 1
            saved += 1

        time.sleep(random.uniform(1.0, 2.0))

    print(f"\n{'='*60}")
    print(f"Generated {saved} new help samples")
    print(f"Total help samples: {idx-1}")

    # Final verification
    print(f"\nSlice coverage check (last 10 samples):")
    all_files = sorted([f for f in os.listdir(OUTPUT_DIR) if f.endswith(".wav")])
    for f in all_files[-10:]:
        _, data = wavfile.read(os.path.join(OUTPUT_DIR, f))
        n = verify_slices(data)
        bar = '█' * n + '░' * (4-n)
        print(f"  {f}: [{bar}] {n}/4 slices")


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--count", type=int, default=600)
    args = p.parse_args()
    generate(args.count)
