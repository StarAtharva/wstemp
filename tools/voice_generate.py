import os
import random
import time
from gtts import gTTS
from gtts.tts import gTTSError

# =========================
# CONFIG
# =========================
OUTPUT_DIR = "help_dataset"
TARGET_SAMPLES = 300   # 🔥 control how many files you want

phrases = [
    "Help help!",
    "Help me help me!",
    "Please help!",
    "Help!",
    "Help me!"
]

# Correct Google domains
languages = [
    ('en', 'com'),      # US
    ('en', 'co.uk'),    # UK
    ('en', 'com.au'),   # Australia
    ('en', 'co.in'),    # India
    ('en', 'com.ng')    # Nigeria
]

# =========================
# SETUP
# =========================
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

count = 1
fail_count = 0

print("🚀 Generating dataset with gTTS...")

# =========================
# MAIN LOOP
# =========================
while count <= TARGET_SAMPLES:

    phrase = random.choice(phrases)
    lang, tld = random.choice(languages)

    filename = f"{OUTPUT_DIR}/help_{count}.mp3"

    try:
        # Slight variation trick
        modified_phrase = phrase + random.choice(["", ".", "!", "..."])

        tts = gTTS(
            text=modified_phrase,
            lang=lang,
            tld=tld,
            slow=random.choice([True, False])
        )

        tts.save(filename)

        print(f"✅ Saved {filename} ({tld})")
        count += 1
        fail_count = 0  # reset on success

        # 🔥 smart delay
        time.sleep(random.uniform(1.2, 2.5))

    except gTTSError as e:
        print(f"⚠️ gTTSError: {e}")
        fail_count += 1

    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        fail_count += 1

    # 🔥 backoff if failing repeatedly
    if fail_count >= 3:
        wait_time = random.uniform(5, 15)
        print(f"⏳ Rate limited? Cooling down for {wait_time:.1f}s...")
        time.sleep(wait_time)
        fail_count = 0

print(f"\n🎯 DONE! Generated {count-1} files")
