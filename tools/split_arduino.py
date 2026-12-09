from pydub import AudioSegment
import os

INPUT_BASE = "dataset"
OUTPUT_BASE = "processed"

for label in ["help", "noise"]:
    input_dir = os.path.join(INPUT_BASE, label)
    output_dir = os.path.join(OUTPUT_BASE, label)
    os.makedirs(output_dir, exist_ok=True)

    count = 1

    for file in os.listdir(input_dir):
        if file.endswith(".wav"):
            audio = AudioSegment.from_wav(os.path.join(input_dir, file))

            for i in range(0, len(audio), 1000):
                chunk = audio[i:i+1000]

                if len(chunk) == 1000:
                    chunk.export(f"{output_dir}/{label}_{count}.wav", format="wav")
                    count += 1

print("✅ Splitting done")
