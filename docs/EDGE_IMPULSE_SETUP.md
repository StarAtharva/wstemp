# Edge Impulse Setup - Quick Guide

## IMPORTANT: File Format
Edge Impulse requires **WAV files** (16kHz, 16-bit, mono), NOT MP3!

Your files have been converted to:
`/home/bhd/Projects/scraper/help_dataset_wav/`

## Training Your Model

### Step 1: Upload Data to Edge Impulse
1. Go to https://edgeimpulse.com → Create new project "WeSafe-KWS"
2. Data Acquisition → Upload Data
3. Select all 331 WAV files from `/home/bhd/Projects/scraper/help_dataset_wav/`
4. Label: "help"
5. Category: Training (80%) and Testing (20%) - Edge Impulse will split automatically

### Step 2: Create Impulse
1. Impulse Design → Create Impulse
2. Window size: 1000ms, Window increase: 500ms
3. Add processing block: Audio (MFCC)
4. Add learning block: Classification
5. Save Impulse

### Step 3: Generate Features
1. MFCC → Generate Features
2. Wait for processing (2-3 minutes)

### Step 4: Train Model
1. Classifier → Neural Network Settings:
   - Training cycles: 50
   - Learning rate: 0.0005
   - Validation set: 20%
2. Start Training
3. Wait 5-10 minutes
4. Check accuracy (should be >90%)

### Step 5: Deploy as Arduino Library
1. Deployment → Arduino Library
2. Optimization: Quantized (int8)
3. Build
4. Download ZIP file

1. Arduino IDE → Sketch → Include Library → Add .ZIP Library
2. Select the downloaded ZIP file

### Step 7: Update ESP32 Code
Open `wesafe_esp32_firmware/wesafe_esp32_firmware.ino`

**Line 32-33:** Replace with your project name:
```cpp
// Change this:
// #include <WeSafe_KWS_inferencing.h>
// To this (use YOUR project name from Edge Impulse):
#include <WeSafe_KWS_inferencing.h>  // Replace with your actual project name
#define USE_EDGE_IMPULSE 1  // Change 0 to 1
```

### Step 8: Upload to ESP32
```
Tools → Board: XIAO_ESP32S3
Tools → PSRAM: OPI PSRAM
Tools → Partition Scheme: Huge APP (3MB)
Upload
```

### Step 9: Test
Open Serial Monitor (115200 baud):
```
Task: Mic_Inference started on Core 0
Edge Impulse KWS enabled
Listening for 'help' keyword (threshold: 0.7)
```

Say "help" → Should see:
```
HELP DETECTED! Confidence: 0.85
!!! PANIC MODE ACTIVATED !!!
```

## Troubleshooting

**"Compilation error"**
- Check library name matches include statement
- Verify PSRAM enabled

**"Low confidence (<0.5)"**
- Speak louder
- Reduce background noise
- Lower threshold from 0.7 to 0.5 in code (line 365)

**"No detection"**
- Check Serial Monitor for "Edge Impulse KWS enabled"
- Verify USE_EDGE_IMPULSE = 1
- Test with button first (GPIO13)
