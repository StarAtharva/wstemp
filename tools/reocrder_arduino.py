"""
reocrder_arduino.py — WeSafe audio capture tool
Records 16kHz 16-bit mono PCM from XIAO ESP32-S3 Sense via serial.

Usage:
  python reocrder_arduino.py
  h  → record a HELP sample
  n  → record a NOISE sample
  l  → toggle live level meter (shows mic amplitude while idle)
  q  → quit

IMPORTANT: Flash record_sound.ino to the ESP32 before running this script.
The sketch streams raw PCM at 921600 baud. Every sample is sent, including
silence — this matches what the firmware sends to the inference engine.
"""

import serial
import wave
import time
import os
import struct
import sys

# =========================
# CONFIG
# =========================
PORT      = "/dev/ttyACM0"   # Linux. Windows: "COM3", Mac: "/dev/cu.usbmodem..."
BAUD      = 921600
DURATION  = 2.0              # seconds per recording (Edge Impulse window = 2.544s,
                             # 2s gives clean single-word samples)
SAMPLE_RATE  = 16000
SAMPLE_WIDTH = 2             # 16-bit = 2 bytes
CHANNELS     = 1

BASE_DIR   = "dataset"
HELP_DIR   = os.path.join(BASE_DIR, "help")
NOISE_DIR  = os.path.join(BASE_DIR, "noise")

os.makedirs(HELP_DIR, exist_ok=True)
os.makedirs(NOISE_DIR, exist_ok=True)

# =========================
# CONNECT + HANDSHAKE
# =========================
print(f"Connecting to {PORT} at {BAUD} baud...")
try:
    ser = serial.Serial(PORT, BAUD, timeout=5)
except serial.SerialException as e:
    print(f"ERROR: {e}")
    print("Check PORT setting and that the ESP32 is connected.")
    sys.exit(1)

print("Waiting for ESP32 READY signal...")
ser.reset_input_buffer()

deadline = time.time() + 10
ready = False
while time.time() < deadline:
    line = ser.readline().decode("utf-8", errors="ignore").strip()
    if line == "READY":
        ready = True
        break
    elif line:
        print(f"  ESP32: {line}")  # show I2S OK / error messages

if not ready:
    print("WARNING: No READY signal received — ESP32 may still be booting.")
    print("Flushing serial buffer and continuing anyway...")

# Flush any startup bytes that arrived before READY
ser.reset_input_buffer()
time.sleep(0.1)

print("✅ Connected")

# =========================
# HELPERS
# =========================
BYTES_PER_SECOND = SAMPLE_RATE * SAMPLE_WIDTH  # 32000 bytes/s
TOTAL_BYTES      = int(DURATION * BYTES_PER_SECOND)

def count_existing(directory, prefix):
    """Return the next available file index."""
    existing = [f for f in os.listdir(directory) if f.startswith(prefix) and f.endswith(".wav")]
    if not existing:
        return 1
    indices = []
    for f in existing:
        try:
            indices.append(int(f.replace(prefix + "_", "").replace(".wav", "")))
        except ValueError:
            pass
    return max(indices) + 1 if indices else 1

def peak_db(data_bytes):
    """Return peak amplitude in dBFS for a chunk of raw int16 PCM bytes."""
    if len(data_bytes) < 2:
        return -96.0
    samples = struct.unpack(f"<{len(data_bytes)//2}h", data_bytes[:len(data_bytes)//2*2])
    peak = max(abs(s) for s in samples) if samples else 0
    if peak == 0:
        return -96.0
    return 20 * (peak / 32768.0).__class__.__mro__[0].__init__  # avoid log import
    # simple version:

import math
def peak_db(data_bytes):
    if len(data_bytes) < 2:
        return -96.0
    samples = struct.unpack(f"<{len(data_bytes)//2}h", data_bytes[:len(data_bytes)//2*2])
    peak = max(abs(s) for s in samples) if samples else 0
    if peak == 0:
        return -96.0
    return 20 * math.log10(peak / 32768.0)

def level_bar(db):
    """ASCII level bar: -60dB to 0dB."""
    clamped = max(-60.0, min(0.0, db))
    filled  = int((clamped + 60) / 60 * 40)
    bar     = "█" * filled + "░" * (40 - filled)
    return f"[{bar}] {db:+.1f} dBFS"

def record(filename):
    """
    Record exactly TOTAL_BYTES of raw PCM from serial and save as WAV.
    Reads in chunks and prints a live level bar so you can see the mic is working.
    """
    ser.reset_input_buffer()

    wf = wave.open(filename, "wb")
    wf.setnchannels(CHANNELS)
    wf.setsampwidth(SAMPLE_WIDTH)
    wf.setframerate(SAMPLE_RATE)

    collected = 0
    chunk_size = 512  # bytes per read — small enough for responsive level display

    print(f"  🎤 Recording {DURATION:.1f}s → {filename}")
    print(f"  Speak clearly, mouth ~20cm from device")
    print()

    while collected < TOTAL_BYTES:
        remaining = TOTAL_BYTES - collected
        to_read   = min(chunk_size, remaining)
        data      = ser.read(to_read)

        if not data:
            print("  WARNING: Serial timeout — no data received")
            break

        wf.writeframes(data)
        collected += len(data)

        # Live level meter — update every ~512 bytes = 16ms
        db  = peak_db(data)
        bar = level_bar(db)
        pct = collected / TOTAL_BYTES * 100
        print(f"\r  {pct:5.1f}%  {bar}", end="", flush=True)

    wf.close()
    print()  # newline after level bar

    actual_duration = collected / BYTES_PER_SECOND
    if abs(actual_duration - DURATION) > 0.05:
        print(f"  ⚠️  Expected {DURATION:.2f}s, got {actual_duration:.2f}s — serial may have dropped bytes")
    else:
        print(f"  ✅ Saved {filename} ({actual_duration:.2f}s, {collected} bytes)")

    return collected

def show_level():
    """Show live level meter until Enter is pressed."""
    print("  Live level meter — press Enter to stop")
    print("  Speak to see the bar move. Aim for -20 to -6 dBFS peak.")
    print()
    ser.reset_input_buffer()
    import threading
    stop_event = threading.Event()

    def _meter():
        while not stop_event.is_set():
            data = ser.read(512)
            if data:
                db  = peak_db(data)
                bar = level_bar(db)
                print(f"\r  {bar}", end="", flush=True)

    t = threading.Thread(target=_meter, daemon=True)
    t.start()
    input()
    stop_event.set()
    t.join(timeout=1)
    print()

# =========================
# MAIN LOOP
# =========================
count_help  = count_existing(HELP_DIR,  "help")
count_noise = count_existing(NOISE_DIR, "noise")

print()
print("Commands:")
print("  h = record HELP sample")
print("  n = record NOISE sample")
print("  l = live level meter (check mic is working)")
print("  q = quit")
print()
print(f"Next help index:  {count_help}")
print(f"Next noise index: {count_noise}")
print()

while True:
    try:
        cmd = input("Command: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print("\nExiting...")
        break

    if cmd == "q":
        print("Exiting...")
        break

    elif cmd == "l":
        show_level()

    elif cmd == "h":
        filename = os.path.join(HELP_DIR, f"help_{count_help}.wav")
        record(filename)
        count_help += 1

    elif cmd == "n":
        filename = os.path.join(NOISE_DIR, f"noise_{count_noise}.wav")
        record(filename)
        count_noise += 1

    else:
        print("  Unknown command. Use h / n / l / q")

ser.close()
