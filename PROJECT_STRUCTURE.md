# WeSafe Project Structure

**Project:** WeSafe — Women's Personal Safety Wearable System  
**Last Updated:** May 2026

---

## What This Project Is

WeSafe is a personal safety device built around a **Seeed Studio XIAO ESP32-S3 Sense** wearable. When the user is in danger — triggered by pressing a physical button or saying "Help" — the system:

1. Sends an emergency SMS with a Google Maps GPS link to pre-saved contacts
2. Creates a local WiFi hotspot on the paired Android phone
3. Connects the ESP32 to that hotspot via BLE credential exchange
4. Uploads burst photos from the ESP32 camera to the Android phone
5. Relays those photos to Google Drive over cellular (4G/5G)

The phone acts as a proxy bridge — the ESP32 never needs internet access directly.

---

## Root Directory Layout

```
womensecurity_new2026/
├── PROJECT_STRUCTURE.md        ← this file
├── firmware/                   ← ESP32 firmware (active development)
├── firmware_legacy/            ← old reference firmware (ESP32-CAM, different hardware)
├── wesafe/                     ← Android app (Kotlin, Gradle)
├── dataset/                    ← audio training data for Edge Impulse KWS model
│   ├── help_dataset_wav/       ← 330 synthetic "help" WAV samples
│   └── noise_dataset_wav/      ← 30 background noise WAV samples
├── record_sound/               ← Arduino sketch for capturing live audio samples
├── tools/                      ← Python & shell scripts for data prep and build
└── docs/                       ← all documentation
    └── hardware_reference/     ← datasheets, schematics, wiki pages
```

---

## Folder Details

### `firmware/` — Active ESP32 Firmware

**Hardware target:** Seeed Studio XIAO ESP32-S3 Sense  
**Language:** C++ (Arduino/ESP-IDF)

| File | Purpose |
|------|---------|
| `wesafe_esp32_firmware.ino` | Main firmware — FreeRTOS dual-core architecture |
| `camera_pins.h` | GPIO pin definitions for OV3660/OV2640 camera |

**Architecture — 3 FreeRTOS tasks:**

- **Core 0 — `Mic_Inference_Task`**  
  Reads PDM microphone via I2S (GPIO42 CLK, GPIO41 DATA, 16kHz).  
  Runs Edge Impulse KWS classifier looking for "help" (>70% confidence).  
  Also polls physical button on GPIO3 (D2 pin) every 10ms.  
  Either trigger calls `triggerPanic()`.

- **Core 1 — `Camera_SD_Task`**  
  Normal mode: captures JPEG every 2s → rolling buffer on SD card (`roll_1.jpg` to `roll_50.jpg`).  
  Panic mode: burst capture every 500ms, sends directly to Android via HTTP POST if WiFi is up, otherwise saves to SD as fallback.

- **Core 1 — `Comms_Task`**  
  Advertises BLE as `"WeSafe_ESP32"`.  
  Exposes 3 GATT characteristics: Panic (notify), WiFi SSID (write), WiFi Password (write).  
  On panic: waits for Android to write WiFi credentials via BLE, then connects to Android hotspot and uploads photos via HTTP POST to `http://<android_ip>:8080/upload`.

**Key BLE UUIDs:**
```
Service:      4fafc201-1fb5-459e-8fcc-c5c9c331914b
Panic:        beb5483e-36e1-4688-b7f5-ea07361b26a8  (Read/Notify)
WiFi SSID:    beb5483e-36e1-4688-b7f5-ea07361b26a9  (Write)
WiFi Pass:    beb5483e-36e1-4688-b7f5-ea07361b26aa  (Write)
```

**Arduino IDE settings required:**
```
Board:            XIAO_ESP32S3
PSRAM:            OPI PSRAM  ← CRITICAL, must be enabled
Partition Scheme: Huge APP (3MB No OTA/1MB SPIFFS)
```

**Status:** Edge Impulse library (`WeSafe-KWS_inferencing.h`) is included in the sketch but the trained model still needs to be exported from Edge Impulse and added as an Arduino library.

---

### `firmware_legacy/` — Old Reference Firmware

**Hardware target:** ESP32-CAM (AI-Thinker style — different pin assignments)  
**Language:** C++ (Arduino)

| File | Purpose |
|------|---------|
| `womenSecurity_production.ino` | Original production firmware |
| `Base64.cpp` / `Base64.h` | Base64 encoding for image upload |
| `MyServerCallbacks.h` | BLE server connect/disconnect callbacks |
| `womenSecurity_production_full_code.xml` | XML backup of the full sketch |

**What it does (simpler approach):**
- Connects to a hardcoded WiFi network
- Captures photos to SD card in a rolling buffer (1.jpg–6.jpg)
- On button press: reads all photos, base64-encodes them, HTTP POSTs directly to a Google Apps Script endpoint
- No BLE credential exchange, no LocalOnlyHotspot, no FreeRTOS

**Why it's kept:** Reference for the original Google Drive upload logic and camera configuration patterns.

---

### `wesafe/` — Android App

**Language:** Kotlin  
**Build system:** Gradle 8.13  
**Package:** `com.bhanu.wesafe`  
**Min SDK:** 24 (Android 7.0) | **Target SDK:** 33 (Android 13)

#### Source Files (`app/src/main/java/com/bhanu/wesafe/`)

| File | Purpose |
|------|---------|
| `LoadingActivity.kt` | Splash screen — shows 1.5s then launches MainActivity |
| `MainActivity.kt` | Main UI: emergency contacts (up to 3, saved in SharedPreferences), permission management, manual test SMS button, BleService start/stop |
| `BleService.kt` | **Core foreground service** — scans for `"WeSafe_ESP32"`, connects via GATT, monitors Panic characteristic, triggers emergency workflow on panic |
| `ImageHttpServer.kt` | NanoHTTPD server on port 8080 — receives raw JPEG bytes from ESP32, saves to `external_files/emergency_images/`, triggers cloud upload |
| `CloudUploader.kt` | Uploads saved JPEGs to Google Drive via Google Apps Script web app URL using OkHttp3 |

#### Emergency Workflow (triggered by BLE Panic notification)

```
1. sendEmergencySms()        → SMS with Google Maps link to all saved contacts
2. startLocalOnlyHotspot()   → Creates offline WiFi hotspot (Android 8+)
3. writeWifiCredentials()    → Writes SSID + password to ESP32 via BLE
4. startHttpServer()         → NanoHTTPD on port 8080 ready to receive photos
```

#### Key Dependencies (`app/build.gradle`)

```gradle
implementation 'org.jetbrains.kotlinx:kotlinx-coroutines-android:1.6.4'
implementation 'androidx.lifecycle:lifecycle-service:2.5.1'
implementation 'org.nanohttpd:nanohttpd:2.3.1'
implementation 'com.squareup.okhttp3:okhttp:4.10.0'
implementation 'com.google.code.gson:gson:2.10'
```

#### Configuration Required Before Use

1. **Google Apps Script URL** — update `GOOGLE_SCRIPT_URL` in `CloudUploader.kt`
2. **Emergency contacts** — entered in the app UI and saved to SharedPreferences
3. **Permissions** — app requests Location, SMS, Bluetooth (Android 12+), WiFi, Notifications

---

### `dataset/` — Edge Impulse Training Data

| Folder | Contents |
|--------|---------|
| `help_dataset_wav/` | 330 WAV files (`help_1.wav` … `help_330.wav`) — synthetic "help" voice samples at 16kHz mono, generated by `tools/voice_generate.py` using Google TTS across 5 English accents |
| `noise_dataset_wav/` | 30 WAV files (`noise_1.wav` … `noise_30.wav`) — background noise samples for the negative class |

**Upload these to Edge Impulse** to train the KWS model, then export as Arduino library and add to `firmware/`.

---

### `record_sound/` — Live Audio Capture Sketch

| File | Purpose |
|------|---------|
| `record_sound.ino` | Arduino sketch for XIAO ESP32-S3 Sense — streams raw PDM microphone audio over serial at 921600 baud. Used with `tools/reocrder_arduino.py` to capture real-world audio samples. Includes DC offset filtering and 4x volume gain. |

---

### `tools/` — Data Preparation & Build Scripts

| File | Purpose |
|------|---------|
| `voice_generate.py` | Generates 300 synthetic "help" MP3 samples using Google TTS (`gTTS`) across 5 English accents (US, UK, AU, India, Nigeria) with phrase variations |
| `convert_mp3_to_wav.sh` | Batch-converts generated MP3s to WAV format (16kHz, 16-bit mono) required by Edge Impulse |
| `generate_noise_samples.sh` | Generates background noise WAV samples for the negative class |
| `reocrder_arduino.py` | Connects to ESP32 over serial (921600 baud) and records live microphone audio to WAV files. Press `h` for "help" sample, `n` for noise. |
| `split_arduino.py` | Splits large Arduino sketch files |
| `test_compile.sh` | Test-compiles the firmware |

---

### `docs/` — Documentation

| File | Purpose |
|------|---------|
| `WESAFE_SYSTEM_DOCUMENTATION.md` | **Master reference** — full system architecture, hardware specs, pin configurations, software flow, setup instructions, testing guide, troubleshooting, performance benchmarks |
| `IMPLEMENTATION_SUMMARY.md` | Quick-reference summary of what's built, what's pending, next steps |
| `SETUP_GUIDE.md` | Step-by-step setup: Google Drive script, Edge Impulse training, ESP32 flashing, Android install |
| `EDGE_IMPULSE_SETUP.md` | Guide for training the KWS model on Edge Impulse and integrating into firmware |
| `EDGE_IMPULSE_UPLOAD_GUIDE.txt` | Dataset upload instructions for Edge Impulse |
| `BUTTON_TEST_INSTRUCTIONS.txt` | How to test the physical emergency button (D2/GPIO3) |
| `HOW_TO_TEST.txt` | General testing instructions |
| `QUICK_START.txt` | Quick-start checklist |
| `TEST_SUMMARY.txt` | Summary of test results |

#### `docs/hardware_reference/` — Hardware Docs

| File | Purpose |
|------|---------|
| `esp32-s3_datasheet.pdf` | ESP32-S3 chip datasheet |
| `OV3660_Camera_Module_Specification.pdf` | OV3660 camera module spec |
| `OV3660_datasheet.pdf` | Full OV3660 sensor datasheet |
| `new-XIAO ESP32S3 Sense_v1.3_SCH_260210(1).pdf` | XIAO ESP32-S3 Sense board schematic |
| `XIAO_ESP32S3_Sense_Pinout.xlsx` | Pinout reference spreadsheet |
| `PCN-XIAO_ESP32-S3_Sense_Series_Camera_Upgrade.pdf` | Camera module product change notice |
| `wiki.seeedstudio.com_*.md` | Offline copies of Seeed Studio wiki pages covering: getting started, camera, microphone, pin multiplexing, filesystem, power consumption, geolocation tracker, TinyML KWS, speech-to-ChatGPT, voice Pomodoro |

---

## System Architecture Summary

```
[XIAO ESP32-S3 Sense Wearable]
  ├── OV3660 Camera → rolling buffer on SD card (50 frames)
  ├── PDM Microphone → Edge Impulse KWS ("help" detection)
  ├── Emergency Button (GPIO3 / D2)
  └── BLE ←──────────────────────────────────────────────────┐
                                                              │
[Android Phone — wesafe app]                                  │
  ├── BleService (foreground, always-on)                      │
  │   ├── Scans for "WeSafe_ESP32"                           │
  │   └── Monitors Panic characteristic ──────────────────────┘
  │
  └── On Panic:
      ├── SMS → emergency contacts (GPS Google Maps link)
      ├── LocalOnlyHotspot (offline WiFi, no internet needed)
      ├── Writes hotspot SSID/password → ESP32 via BLE
      └── ImageHttpServer (NanoHTTPD, port 8080)
          └── Receives photos from ESP32 via WiFi
              └── CloudUploader → Google Drive (via cellular 4G/5G)
```

---

## Pin Configuration (XIAO ESP32-S3 Sense)

| Function | Pins | Notes |
|----------|------|-------|
| Camera (OV3660) | GPIO10-18, 38-40, 47-48 | 14 pins total |
| Microphone (PDM) | GPIO42 (CLK), GPIO41 (DATA) | I2S PDM mode |
| SD Card (SPI) | GPIO21 (CS), GPIO7-9 | FAT32, max 32GB |
| Emergency Button | GPIO3 (D2) | INPUT_PULLUP, active LOW |
| User LED | GPIO21 | OUTPUT |

---

## Current Status

| Component | Status |
|-----------|--------|
| Android app | ✅ Complete — needs Google Apps Script URL configured |
| ESP32 firmware skeleton | ✅ Complete — FreeRTOS, BLE, camera, SD, mic all wired up |
| Edge Impulse KWS model | ⏳ Pending — dataset ready (330 samples), model not yet trained |
| Dataset | ✅ 330 "help" + 30 noise WAV samples ready for upload |
| End-to-end testing | ⏳ Pending |
