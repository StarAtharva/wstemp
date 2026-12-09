"""
generate_noise.py — Regenerate noise samples for WeSafe KWS
============================================================
The previous noise samples were pure electronic noise at RMS ~63,
while help samples have RMS ~3000. The model learned amplitude, not
speech features — any real sound scored as "help".

This script generates noise samples that are:
  1. Real speech words (NOT "help") via gTTS — same spectral character
     as the help samples so the model must learn content, not volume
  2. Normalised to the same RMS as help samples (~2500-3500)
  3. Mixed with background noise at realistic SNR (15-25 dB)
  4. Diverse: numbers, names, common words, sentences across 5 accents

The model will then learn: "help" = specific word pattern,
not "any loud sound".
"""

import os, sys, io, time, random, math
import numpy as np
from scipy.io import wavfile
from scipy import signal as scipy_signal

try:
    from gtts import gTTS
    from gtts.tts import gTTSError
except ImportError:
    print("pip install gtts"); sys.exit(1)

try:
    from pydub import AudioSegment
    from pydub.effects import normalize
except ImportError:
    print("pip install pydub"); sys.exit(1)

# ── Config ────────────────────────────────────────────────────────────────────
SAMPLE_RATE  = 16000
DURATION_S   = 2.0
TARGET_LEN   = int(SAMPLE_RATE * DURATION_S)
TARGET_RMS   = 2800   # match help samples (~3000 RMS)

OUTPUT_DIR   = os.path.join(os.path.dirname(__file__), "..", "dataset", "noise_dataset_wav")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── Non-help phrases ──────────────────────────────────────────────────────────
# These must be words the device will hear in normal use that should NOT trigger.
# Includes: names, numbers, common commands, random sentences, similar-sounding words
NOISE_PHRASES = [
    # Common names (including "Bhanu" since you tested that)
    "bhanu", "hello", "okay", "yes", "no", "stop", "go",
    "one two three", "four five six", "seven eight nine",
    "what time is it", "turn on the light", "play some music",
    "good morning", "good night", "thank you", "you are welcome",
    "open the door", "close the window", "call my friend",
    "set a timer", "send a message", "take a photo",
    "how are you", "I am fine", "see you later",
    "weather today", "navigate home", "remind me",
    # Similar-sounding but NOT help
    "kelp", "yelp", "whelp", "hemp",
    "held", "helm", "hell", "heel",
    # Random everyday speech
    "the quick brown fox", "I need some water",
    "where are my keys", "let me check that",
    "sounds good to me", "I will be right back",
    "can you hear me", "testing one two",
    "please be quiet", "not right now",
    "I am busy", "call me later",
    "what did you say", "never mind",
    "okay google", "hey siri", "alexa",
    "turn off the alarm", "snooze",
    "battery low", "charging complete",
    "incoming call", "new message",
]

ACCENTS = [
    ("en", "com",    "US"),
    ("en", "co.uk",  "UK"),
    ("en", "com.au", "AU"),
    ("en", "co.in",  "India"),
    ("en", "com.ng", "Nigeria"),
]

# ── Helpers ───────────────────────────────────────────────────────────────────

def normalise_to_rms(arr: np.ndarray, target_rms: float) -> np.ndarray:
    """Scale array so its RMS equals target_rms."""
    current_rms = np.sqrt(np.mean(arr.astype(np.float64) ** 2))
    if current_rms < 1.0:
        return arr  # silence — don't amplify noise floor
    scale = target_rms / current_rms
    result = arr.astype(np.float64) * scale
    # Hard clip to int16 range
    result = np.clip(result, -32768, 32767)
    return result.astype(np.int16)


def add_background_noise(arr: np.ndarray, snr_db: float) -> np.ndarray:
    """Add white noise at given SNR to make it sound like a real environment."""
    signal = arr.astype(np.float64)
    sig_power = np.mean(signal ** 2)
    if sig_power < 1.0:
        return arr
    noise_power = sig_power / (10 ** (snr_db / 10.0))
    noise = np.random.normal(0, math.sqrt(noise_power), len(signal))
    mixed = signal + noise
    mixed = np.clip(mixed, -32768, 32767)
    return mixed.astype(np.int16)


def pad_or_trim(arr: np.ndarray, target: int) -> np.ndarray:
    if len(arr) >= target:
        return arr[:target]
    pad = np.zeros(target - len(arr), dtype=arr.dtype)
    # Random position within window
    offset = random.randint(0, target - len(arr))
    result = np.zeros(target, dtype=arr.dtype)
    result[offset:offset + len(arr)] = arr
    return result


def gtts_to_int16(phrase: str, lang: str, tld: str, slow: bool = False):
    """Fetch gTTS audio and return as int16 numpy array at 16kHz."""
    try:
        tts = gTTS(text=phrase, lang=lang, tld=tld, slow=slow)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        seg = AudioSegment.from_mp3(buf)
        seg = seg.set_frame_rate(SAMPLE_RATE).set_channels(1).set_sample_width(2)
        seg = normalize(seg)
        raw = np.frombuffer(seg.raw_data, dtype=np.int16).copy()
        return raw
    except Exception as e:
        print(f"  gTTS error: {e}")
        return None


def save_wav(path: str, data: np.ndarray):
    wavfile.write(path, SAMPLE_RATE, data)


# ── Main ──────────────────────────────────────────────────────────────────────

def generate(target_count: int = 150):
    existing = [f for f in os.listdir(OUTPUT_DIR) if f.endswith(".wav")]
    idx = len(existing) + 1
    saved = 0

    print(f"Generating {target_count} noise samples (real speech, normalised to RMS ~{TARGET_RMS})")
    print(f"Starting from noise_{idx}.wav\n")

    # Build job list: each phrase × multiple accents × augmentations
    jobs = []
    for phrase in NOISE_PHRASES:
        lang, tld, _ = random.choice(ACCENTS)
        slow = random.choice([True, False])
        jobs.append((phrase, lang, tld, slow))

    # Shuffle and repeat until we have enough
    while len(jobs) < target_count:
        jobs += jobs
    random.shuffle(jobs)

    for phrase, lang, tld, slow in jobs:
        if saved >= target_count:
            break

        print(f"[{saved+1}/{target_count}] '{phrase}' ({tld}, slow={slow})")

        raw = None
        for attempt in range(3):
            raw = gtts_to_int16(phrase, lang, tld, slow)
            if raw is not None:
                break
            wait = random.uniform(3, 8)
            print(f"  Retry {attempt+1}/3 in {wait:.1f}s...")
            time.sleep(wait)

        if raw is None:
            print("  SKIP")
            continue

        # Normalise to same RMS as help samples
        normed = normalise_to_rms(raw, TARGET_RMS)

        # Pad/trim to 2s window
        padded = pad_or_trim(normed, TARGET_LEN)

        # Add light background noise (realistic environment)
        snr = random.uniform(15, 25)
        final = add_background_noise(padded, snr_db=snr)

        out_path = os.path.join(OUTPUT_DIR, f"noise_{idx}.wav")
        save_wav(out_path, final)

        # Verify RMS
        rms = math.sqrt(np.mean(final.astype(np.float64) ** 2))
        print(f"  ✅ noise_{idx}.wav  rms={rms:.0f}  snr={snr:.0f}dB")

        idx   += 1
        saved += 1

        time.sleep(random.uniform(0.8, 1.8))

    print(f"\n✅ Done — {saved} noise samples generated")
    print(f"Total in {OUTPUT_DIR}: {idx-1} files")

    # Verify
    print("\nVerification:")
    all_files = [f for f in os.listdir(OUTPUT_DIR) if f.endswith(".wav")]
    rms_vals = []
    for f in all_files[:20]:
        _, data = wavfile.read(os.path.join(OUTPUT_DIR, f))
        rms_vals.append(math.sqrt(np.mean(data.astype(np.float64)**2)))
    print(f"  Noise RMS: mean={np.mean(rms_vals):.0f}, min={np.min(rms_vals):.0f}, max={np.max(rms_vals):.0f}")
    print(f"  Help RMS target: ~3000")
    print(f"  Ratio: {np.mean(rms_vals)/3000:.2f}x  (should be close to 1.0)")


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--count", type=int, default=150)
    args = p.parse_args()
    generate(args.count)
