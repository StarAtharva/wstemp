#!/bin/bash

# Generate silent/noise samples for Edge Impulse "unknown" class
OUTPUT_DIR="/home/bhd/Projects/scraper/noise_dataset_wav"
mkdir -p "$OUTPUT_DIR"

echo "Generating 30 noise/silence samples..."

for i in {1..30}; do
    # Generate 2.5 seconds of silence with tiny random noise
    ffmpeg -f lavfi -i anoisesrc=d=2.5:c=pink:r=16000:a=0.01 \
           -ar 16000 -ac 1 -sample_fmt s16 \
           "$OUTPUT_DIR/noise_$i.wav" -y -loglevel error
    echo "[$i/30] Created noise_$i.wav"
done

echo ""
echo "✅ Done! Created 30 noise samples in $OUTPUT_DIR"
echo "Upload these to Edge Impulse with label 'unknown'"
