# WeSafe - Complete Setup Guide

## ✅ Status: 95% Complete - Ready for Testing!

---

## 🚀 Quick Start (4 Steps)

### Step 1: Deploy Google Drive Script (5 minutes)

1. **Create Google Drive Folder**
   - Go to [Google Drive](https://drive.google.com)
   - Create folder: "WeSafe Evidence"
   - Open folder, copy ID from URL: `https://drive.google.com/drive/folders/YOUR_FOLDER_ID`

2. **Deploy Apps Script**
   - Go to [script.google.com](https://script.google.com)
   - Click "New Project"
   - Delete default code, paste this:

```javascript
function doPost(e) {
  try {
    var folder = DriveApp.getFolderById("YOUR_FOLDER_ID"); // Replace with your folder ID
    var blob = Utilities.newBlob(Utilities.base64Decode(e.parameter.file), 'image/jpeg', e.parameter.filename);
    var file = folder.createFile(blob);
    
    return ContentService.createTextOutput(JSON.stringify({
      'status': 'success',
      'fileId': file.getId(),
      'fileUrl': file.getUrl()
    })).setMimeType(ContentService.MimeType.JSON);
    
  } catch (error) {
    return ContentService.createTextOutput(JSON.stringify({
      'status': 'error',
      'message': error.toString()
    })).setMimeType(ContentService.MimeType.JSON);
  }
}
```

3. **Deploy as Web App**
   - Click "Deploy" → "New Deployment"
   - Type: "Web App"
   - Execute as: **Me**
   - Who has access: **Anyone**
   - Click "Deploy"
   - Copy the Web App URL

4. **Update Android App**
   - Open: `wesafe/app/src/main/java/com/bhanu/wesafe/CloudUploader.kt`
   - Line 13: Replace `YOUR_SCRIPT_ID` with your URL
   - Rebuild: `cd wesafe && ./gradlew assembleDebug`

---

### Step 2: Train Voice Model (Optional - 30 minutes)

**Option A: Skip for Now (Use Button Only)**
- The ESP32 firmware works with just the physical button
- Voice trigger can be added later

**Option B: Add Voice Trigger**

1. **Create Edge Impulse Project**
   - Go to [edgeimpulse.com](https://edgeimpulse.com)
   - Create new project: "WeSafe-KWS"

2. **Record Audio Samples**
   - Use your phone or XIAO ESP32S3 Sense
   - Record 50+ clips of "Help, Help" (1 second each)
   - Record 50+ clips of noise/other words
   - Split 80/20 train/test

3. **Train Model**
   - Create Impulse: Audio (MFCC) → Classification
   - Generate features
   - Train Neural Network (CNN)
   - Test accuracy (aim for >90%)

4. **Deploy to Arduino**
   - Deployment → Arduino Library
   - Build → Download ZIP
   - Arduino IDE → Sketch → Include Library → Add .ZIP Library

5. **Update ESP32 Code**
   - Open `wesafe_esp32_firmware.ino`
   - Add at top: `#include <YourProject_inferencing.h>`
   - In `Mic_Inference_Task`, replace placeholder with:

```cpp
// Run inference
signal_t signal;
signal.total_length = EI_CLASSIFIER_RAW_SAMPLE_COUNT;
signal.get_data = &microphone_audio_signal_get_data;
ei_impulse_result_t result = {0};

EI_IMPULSE_ERROR r = run_classifier(&signal, &result, false);
if (r == EI_IMPULSE_OK) {
  // Check if "Help" detected (adjust index based on your labels)
  if (result.classification[0].value > 0.8) {
    triggerPanic();
  }
}
```

---

### Step 3: Flash ESP32 Firmware (10 minutes)

1. **Prepare Hardware**
   - Insert microSD card (FAT32, max 32GB)
   - Install camera module
   - Connect antenna

2. **Arduino IDE Settings**
   ```
   Tools → Board: "XIAO_ESP32S3"
   Tools → PSRAM: "OPI PSRAM" ← CRITICAL!
   Tools → Partition Scheme: "Huge APP (3MB No OTA/1MB SPIFFS)"
   Tools → Upload Speed: "921600"
   ```

3. **Upload Firmware**
   - Open `wesafe_esp32_firmware.ino`
   - Click Upload
   - Wait for "Done uploading"

4. **Verify Serial Output**
   - Open Serial Monitor (115200 baud)
   - Should see:
   ```
   === WeSafe ESP32-S3 Initializing ===
   Camera initialized successfully
   SD Card Type: SDHC
   SD Card Size: 32000MB
   Microphone initialized successfully
   BLE Server started - Waiting for connections...
   === WeSafe Initialization Complete ===
   ```

---

### Step 4: Install & Test Android App (5 minutes)

1. **Install APK**
   ```bash
   adb install wesafe/app/build/outputs/apk/debug/app-debug.apk
   ```

2. **Grant Permissions**
   - Open WeSafe app
   - Click "Grant Permissions" when prompted
   - Allow ALL permissions:
     - ✓ Location (Fine & Coarse)
     - ✓ Bluetooth (Scan & Connect)
     - ✓ SMS
     - ✓ Notifications
     - ✓ Nearby WiFi Devices

3. **Add Emergency Contacts**
   - Enter 1-3 phone numbers
   - Click "Save Contacts"

4. **Test Connection**
   - Power on ESP32
   - Wait 10 seconds
   - Status should change to "Connected to WeSafe device"

5. **Test Emergency (Button)**
   - Press GPIO13 button on ESP32
   - Android should:
     - Receive BLE notification
     - Send SMS to contacts
     - Start LocalOnlyHotspot
     - Receive photos from ESP32
   - Check Google Drive for uploaded photos

---

## 🔧 Troubleshooting

### Android App Issues

**"Permissions Denied"**
- Go to Settings → Apps → WeSafe → Permissions
- Enable all permissions manually

**"LocalOnlyHotspot Failed"**
- Disable any existing WiFi hotspot
- Check Android version (requires Android 8.0+)
- On Android 13+, ensure NEARBY_WIFI_DEVICES granted

**"BLE Not Connecting"**
- Enable Bluetooth
- Enable Location services (required for BLE scan)
- Restart ESP32 and app

### ESP32 Issues

**"Camera init failed"**
- Check PSRAM enabled (Tools → PSRAM: OPI PSRAM)
- Verify camera ribbon cable connection
- Try reducing frame size to FRAMESIZE_QVGA

**"SD Card Mount Failed"**
- Reformat SD card to FAT32
- Check max size (32GB)
- Verify card inserted correctly (gold contacts inward)

**"BLE Not Advertising"**
- Check Serial Monitor for errors
- Restart ESP32
- Verify antenna installed

---

## 📊 System Performance

| Metric | Expected Value |
|--------|---------------|
| BLE Connection Time | 3-5 seconds |
| Emergency SMS Delay | 1-2 seconds |
| LocalOnlyHotspot Start | 4-6 seconds |
| WiFi Connection (ESP32) | 5-8 seconds |
| Photo Upload (per image) | 2-3 seconds |
| **Total Emergency Response** | **20-30 seconds** |

---

## 🎯 Next Steps After Testing

1. **Optimize Power**
   - Implement deep sleep between captures
   - Reduce camera frame rate
   - Use motion detection

2. **Enhance Security**
   - Encrypt photos on SD card
   - Add HTTPS to local server
   - Implement BLE pairing

3. **Improve UX**
   - Add live camera preview
   - Show upload progress
   - Battery level indicator

4. **Production Ready**
   - Sign APK for release
   - Add crash reporting
   - Create user manual

---

## 📞 Support

**Common Issues:**
- Check Serial Monitor output (ESP32)
- Check Logcat output (Android)
- Verify all permissions granted
- Ensure SD card formatted correctly

**Hardware:**
- XIAO ESP32S3 Sense: [Seeed Studio Wiki](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/)
- Edge Impulse: [Documentation](https://docs.edgeimpulse.com/)

---

**Version:** 1.0.0  
**Last Updated:** April 24, 2026  
**Status:** Ready for Testing ✅
