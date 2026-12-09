#!/bin/bash

# Convert MP3 files to WAV format for Edge Impulse
# Edge Impulse requires: 16kHz, 16-bit, mono WAV files

INPUT_DIR="/home/bhd/Projects/scraper/help_dataset"
OUTPUT_DIR="/home/bhd/Projects/scraper/help_dataset_wav"

# Create output directory
mkdir -p "$OUTPUT_DIR"

echo "Converting MP3 files to WAV format..."
echo "Input: $INPUT_DIR"
echo "Output: $OUTPUT_DIR"
echo ""

# Counter
count=0
total=$(ls "$INPUT_DIR"/*.mp3 2>/dev/null | wc -l)

# Convert each MP3 file
for mp3_file in "$INPUT_DIR"/*.mp3; do
    if [ -f "$mp3_file" ]; then
        # Get filename without path and extension
        filename=$(basename "$mp3_file" .mp3)
        
        # Output WAV file path
        wav_file="$OUTPUT_DIR/${filename}.wav"
        
        # Convert: 16kHz sample rate, 16-bit, mono
        ffmpeg -i "$mp3_file" -ar 16000 -ac 1 -sample_fmt s16 "$wav_file" -y -loglevel error
        
        count=$((count + 1))
        echo "[$count/$total] Converted: ${filename}.wav"
    fi
done

echo ""
echo "Conversion complete!"
echo "Total files converted: $count"
echo "Output directory: $OUTPUT_DIR"
echo ""
echo "Now upload the WAV files from $OUTPUT_DIR to Edge Impulse"
