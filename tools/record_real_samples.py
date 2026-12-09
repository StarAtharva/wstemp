"""
record_real_samples.py — Record real voice samples from XIAO ESP32-S3
======================================================================
Flash record_sound.ino to the ESP32 first, then run this script.

This records YOUR real voice saying "help help" so the model can be
retrained on actual mic output instead of synthetic TTS.

Usage:
  python3 tools/record_real_samples.py

Commands:
  h  = record a HELP HELP sample (say "help help" clearly)
  n  = record a NOISE sample (say any other word or sentence)
  s  = record a SILENCE sample (stay quiet)
  l  = live level meter (check mic is working before recording)
  q  = quit

After recording, upload the new samples to Edge Impulse alongside
the existing synthetic dataset and retrain.

Target: record at least 50 "help help" samples in your own voice.
Say it naturally — the way you would in an emergency.
Vary: loud, normal volume, different distances from device.
"""

import serial
import wave
import time
import os
import struct
import math
import sys
import threading

# ── Config ────────────────────────────────────────────────────────────────────
PORT         = "/dev/ttyACM0"
BAUD         = 921600
DURATION_S   = 2.0          # 2s matches the model window exactly
SAMPLE_RATE  = 16000
SAMPLE_WIDTH = 2            # 16-bit
CHANNELS     = 1

# Output folders — these go straight into the existing dataset
BASE_DIR     = os.path.join(os.path.dirname(__file__), "..", "dataset")
HELP_DIR     = os.path.join(BASE_DIR, "help_dataset_wav")
NOISE_DIR    = os.path.join(BASE_DIR, "noise_dataset_wav")
SILENCE_DIR  = os.path.join(BASE_DIR, "silence_dataset_wav")

for d in [HELP_DIR, NOISE_DIR, SILENCE_DIR]:
    os.makedirs(d, exist_ok=True)

BYTES_PER_SEC = SAMPLE_RATE * SAMPLE_WIDTH   # 32000 bytes/s
TOTAL_BYTES   = int(DURATION_S * BYTES_PER_SEC)

# ── Helpers ───────────────────────────────────────────────────────────────────

def next_index(directory, prefix):
    files = [f for f in os.listdir(directory)
             if f.startswith(prefix) and f.endswith(".wav")]
    if not files:
        return 1
    indices = []
    for f in files:
        try:
            indices.append(int(f.replace(f"{prefix}_", "").replace(".wav", "")))
        except ValueError:
            pass
    return max(indices) + 1 if indices else 1


def peak_db(raw_bytes):
    if len(raw_bytes) < 2:
        return -96.0
    n = len(raw_bytes) // 2
    samples = struct.unpack(f"<{n}h", raw_bytes[:n*2])
    peak = max(abs(s) for s in samples) if samples else 0
    if peak == 0:
        return -96.0
    return 20 * math.log10(peak / 32768.0)


def level_bar(db):
    clamped = max(-60.0, min(0.0, db))
    filled  = int((clamped + 60) / 60 * 40)
    colour  = "█" if db > -20 else "▒"
    bar     = colour * filled + "░" * (40 - filled)
    return f"[{bar}] {db:+.1f} dBFS"


def record(ser, filename, label):
    """Record exactly TOTAL_BYTES of PCM and save as WAV."""
    ser.reset_input_buffer()

    wf = wave.open(filename, "wb")
    wf.setnchannels(CHANNELS)
    wf.setsampwidth(SAMPLE_WIDTH)
    wf.setframerate(SAMPLE_RATE)

    collected = 0
    chunk     = 512

    # Countdown
    for i in [3, 2, 1]:
        print(f"\r  {i}...", end="", flush=True)
        time.sleep(0.4)
    print(f"\r  🎤 Recording '{label}' — speak now!        ")

    while collected < TOTAL_BYTES:
        to_read = min(chunk, TOTAL_BYTES - collected)
        data    = ser.read(to_read)
        if not data:
            print("  WARNING: serial timeout")
            break
        wf.writeframes(data)
        collected += len(data)

        db  = peak_db(data)
        bar = level_bar(db)
        pct = collected / TOTAL_BYTES * 100
        print(f"\r  {pct:5.1f}%  {bar}", end="", flush=True)

    wf.close()
    print()

    actual = collected / BYTES_PER_SEC
    if abs(actual - DURATION_S) > 0.05:
        print(f"  ⚠️  Got {actual:.2f}s (expected {DURATION_S:.2f}s)")
    else:
        print(f"  ✅ Saved: {filename}  ({actual:.2f}s)")

    return collected


def live_meter(ser):
    """Show live level meter until Enter is pressed."""
    print("  Live meter — press Enter to stop")
    print("  Aim for -20 to -6 dBFS when speaking normally")
    ser.reset_input_buffer()
    stop = threading.Event()

    def _run():
        while not stop.is_set():
            data = ser.read(512)
            if data:
                print(f"\r  {level_bar(peak_db(data))}", end="", flush=True)

    t = threading.Thread(target=_run, daemon=True)
    t.start()
    input()
    stop.set()
    t.join(timeout=1)
    print()


# ── Connect ───────────────────────────────────────────────────────────────────

print(f"Connecting to {PORT} at {BAUD} baud...")
try:
    ser = serial.Serial(PORT, BAUD, timeout=5)
except serial.SerialException as e:
    print(f"ERROR: {e}")
    print("Check PORT and that record_sound.ino is flashed to the ESP32")
    sys.exit(1)

print("Waiting for READY signal from ESP32...")
ser.reset_input_buffer()
deadline = time.time() + 10
ready = False
while time.time() < deadline:
    line = ser.readline().decode("utf-8", errors="ignore").strip()
    if line == "READY":
        ready = True
        break
    elif line:
        print(f"  ESP32: {line}")

if not ready:
    print("WARNING: No READY signal — continuing anyway")

ser.reset_input_buffer()
time.sleep(0.1)
print("✅ Connected\n")

# ── Counts ────────────────────────────────────────────────────────────────────

hi = next_index(HELP_DIR,    "help")
ni = next_index(NOISE_DIR,   "noise")
si = next_index(SILENCE_DIR, "silence")

print("=" * 55)
print("  WeSafe Real Voice Recorder")
print("=" * 55)
print(f"  Existing help:    {hi-1:4d} samples")
print(f"  Existing noise:   {ni-1:4d} samples")
print(f"  Existing silence: {si-1:4d} samples")
print()
print("  Commands:")
print("    h = record HELP HELP  (say 'help help' clearly)")
print("    n = record NOISE      (say any other word/sentence)")
print("    s = record SILENCE    (stay completely quiet)")
print("    l = live level meter  (check mic before recording)")
print("    q = quit")
print()
print("  TIP: Record at least 50 'help help' samples.")
print("  Vary volume, distance, speed. Say it like an emergency.")
print("=" * 55)
print()

# ── Main loop ─────────────────────────────────────────────────────────────────

while True:
    try:
        cmd = input("Command [h/n/s/l/q]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print("\nExiting...")
        break

    if cmd == "q":
        print("Done.")
        break

    elif cmd == "l":
        live_meter(ser)

    elif cmd == "h":
        path = os.path.join(HELP_DIR, f"help_{hi}.wav")
        print(f"\n  Recording help_{hi}.wav")
        print("  Say: 'help help'  (say it twice, clearly)")
        record(ser, path, "help help")
        hi += 1
        print(f"  Total help samples: {hi-1}")

    elif cmd == "n":
        path = os.path.join(NOISE_DIR, f"noise_{ni}.wav")
        print(f"\n  Recording noise_{ni}.wav")
        print("  Say any word or sentence that is NOT 'help'")
        record(ser, path, "noise")
        ni += 1
        print(f"  Total noise samples: {ni-1}")

    elif cmd == "s":
        path = os.path.join(SILENCE_DIR, f"silence_{si}.wav")
        print(f"\n  Recording silence_{si}.wav")
        print("  Stay completely quiet")
        record(ser, path, "silence")
        si += 1
        print(f"  Total silence samples: {si-1}")

    else:
        print("  Unknown command")

    print()

ser.close()
print(f"\nFinal counts:")
print(f"  help:    {hi-1}")
print(f"  noise:   {ni-1}")
print(f"  silence: {si-1}")
print()
print("Next steps:")
print("  1. Run: python3 tools/split_dataset.py  (rebuild train/test split)")
print("  2. Upload new samples to Edge Impulse")
print("  3. Retrain the model")
