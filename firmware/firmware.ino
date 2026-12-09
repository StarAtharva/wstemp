/*
 * WeSafe ESP32-S3 Firmware - Women's Security Wearable Device
 * Version: 1.3.0 — Mic API fix (ESP_I2S.h), confirmed working
 *
 * Hardware: Seeed Studio XIAO ESP32-S3 Sense
 *
 * System Architecture:
 * - Core 0: Edge Impulse KWS (Keyword Spotting) - "Help" detection + button polling
 * - Core 1: Camera + SD Card (Rolling buffer) + BLE/WiFi Communication
 *
 * Pin Configuration:
 * - Camera:      GPIO10-18, 38-40, 47-48 (14 pins)
 * - Microphone:  GPIO42 (CLK), GPIO41 (DATA) — I2S PDM
 * - SD Card:     GPIO21 (CS), GPIO7 (SCK), GPIO8 (MISO), GPIO9 (MOSI)
 * - Button:      GPIO3  (D2) — INPUT_PULLUP, active LOW
 * - Status LED:  GPIO2  (onboard LED on XIAO ESP32-S3, active HIGH)
 *
 * Changes in v1.3.0:
 * - FIXED: Replaced driver/i2s.h with ESP_I2S.h (arduino-esp32 v3.x API)
 *          The old API was reading from the wrong channel — mic returned zeros.
 *          Confirmed working in wesafe_kws_test sketch first.
 * - FIXED: Mic gain set to 8× (matches Seeed official example for this mic)
 * - FIXED: KWS capture task stack raised to 32KB (was 8KB — caused WDT crashes)
 * - FIXED: KWS capture task pinned to Core 1 (same as ESP_I2S driver)
 */

#include <Arduino.h>
#include <vector>
#include "esp_camera.h"
#include "FS.h"
#include "SD.h"
#include "SPI.h"
#include <ESP_I2S.h>          // arduino-esp32 v3.x — replaces driver/i2s.h
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>
#include <WiFi.h>
#include <HTTPClient.h>

// ── Edge Impulse KWS ─────────────────────────────────────────────────────────
// Library: WeSafe-KWS_inferencing
// Model:   WeSafe-KWS v11, 3 labels: help / noise / silence
// Uses continuous sliding-window inference (run_classifier_continuous)
#define EIDSP_QUANTIZE_FILTERBANK 0
#include <WeSafe-KWS_inferencing.h>
#define USE_EDGE_IMPULSE 1

// Threshold — trigger panic when help confidence exceeds this value.
// 0.45 is intentionally lower than the model default (0.6) because
// the training data is synthetic TTS; real voice may score slightly lower.
#undef  EI_CLASSIFIER_THRESHOLD
#define EI_CLASSIFIER_THRESHOLD 0.45f

// I2S instance for PDM microphone (ESP_I2S.h, arduino-esp32 v3.x)
static I2SClass I2S_MIC;

// ==================== Pin Definitions ====================
#define CAMERA_MODEL_XIAO_ESP32S3
#include "camera_pins.h"

#define BUTTON_PIN   3   // D2 (GPIO3) — emergency button, INPUT_PULLUP
#define LED_PIN      2   // GPIO2 — onboard LED on XIAO ESP32-S3 (was GPIO21, conflicted with SD CS)
#define SD_CS_PIN    21  // GPIO21 — SD card chip select

// Button timing
#define BUTTON_LONG_PRESS_MS  3000
#define BUTTON_DEBOUNCE_MS    50

// ==================== BLE UUIDs ====================
#define SERVICE_UUID        "4fafc201-1fb5-459e-8fcc-c5c9c331914b"
#define PANIC_CHAR_UUID     "beb5483e-36e1-4688-b7f5-ea07361b26a8"
#define WIFI_SSID_CHAR_UUID "beb5483e-36e1-4688-b7f5-ea07361b26a9"
#define WIFI_PASS_CHAR_UUID "beb5483e-36e1-4688-b7f5-ea07361b26aa"
#define STATUS_CHAR_UUID    "beb5483e-36e1-4688-b7f5-ea07361b26ab"  // NEW: device status

// ==================== Global State ====================
volatile bool panicMode    = false;
volatile bool cancelMode   = false;   // set by long-press to cancel alert

String wifiSSID     = "";
String wifiPassword = "";
String androidServerIP = "";

BLEServer*         pServer                = NULL;
BLECharacteristic* pPanicCharacteristic   = NULL;
BLECharacteristic* pWiFiSSIDCharacteristic = NULL;
BLECharacteristic* pWiFiPassCharacteristic = NULL;
BLECharacteristic* pStatusCharacteristic  = NULL;

bool deviceConnected = false;
int  imageCounter    = 1;      // rolling buffer counter (normal mode, 1-50)
int  burstCounter    = 0;      // panic burst counter — never resets, never overwrites

// SD card mutex — all SD access must take this semaphore first
SemaphoreHandle_t sdMutex = NULL;

// ── Edge Impulse continuous inference state ───────────────────────────────────
// Model v11: 3 labels (help / noise / silence), 2000ms window, 4 slices
// EI_CLASSIFIER_RAW_SAMPLE_COUNT = 32000 samples (2.0s at 16kHz)
// EI_CLASSIFIER_SLICE_SIZE       = 8000  samples (0.5s per slice)
// We maintain a double-buffer so the capture task and inference task don't block each other
#if USE_EDGE_IMPULSE
typedef struct {
  int16_t *buffers[2];          // double buffer
  uint8_t  buf_select;          // which buffer is being filled
  volatile uint8_t  buf_ready;  // 1 = a slice is ready for inference
                                // MUST be volatile — written by capture task,
                                // read by inference task; without volatile the
                                // compiler caches the value and inference never
                                // sees the update
  uint32_t buf_count;           // samples written into current buffer
  uint32_t n_samples;           // = EI_CLASSIFIER_SLICE_SIZE
} kws_inference_t;

static kws_inference_t kws_inference;
static volatile bool   kws_record_status = false;
static TaskHandle_t    Task_KWS_Capture  = NULL;
#endif

// ==================== FreeRTOS Task Handles ====================
TaskHandle_t Task_Mic_Inference;
TaskHandle_t Task_Camera_SD;
TaskHandle_t Task_Comms;

// ==================== Forward Declarations ====================
void     connectToWiFi();
void     triggerPanic();
void     triggerCancel();
void     captureAndSaveRolling();
void     captureAndSendBurst();
void     drainCameraFrameBuffers();   // flush stale DMA frames on mode transition
void     writeFile(fs::FS &fs, const char *path, uint8_t *data, size_t len);
void     uploadPhotosToAndroid();
void     uploadSinglePhoto(const String &filename);
void     Mic_Inference_Task(void *pvParameters);
void     Camera_SD_Task(void *pvParameters);
void     Comms_Task(void *pvParameters);
void     ledBlink(int times, int onMs, int offMs);
#if USE_EDGE_IMPULSE
bool     kws_init();
void     kws_deinit();
static void kws_capture_task(void *arg);
static int  kws_get_data(size_t offset, size_t length, float *out_ptr);
#endif

// ==================== BLE Callbacks ====================
class MyServerCallbacks : public BLEServerCallbacks {
  void onConnect(BLEServer* pServer) override {
    deviceConnected = true;
    Serial.println("[BLE] Client connected");
  }
  void onDisconnect(BLEServer* pServer) override {
    deviceConnected = false;
    Serial.println("[BLE] Client disconnected — restarting advertising");
    BLEDevice::startAdvertising();
  }
};

class WiFiCredentialsCallback : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic *pChar) override {
    String value = String(pChar->getValue().c_str());
    if (pChar->getUUID().toString() == WIFI_SSID_CHAR_UUID) {
      wifiSSID = value;
      Serial.println("[BLE] Received WiFi SSID");
    } else if (pChar->getUUID().toString() == WIFI_PASS_CHAR_UUID) {
      wifiPassword = value;
      Serial.println("[BLE] Received WiFi password");
    }
  }
};

// ==================== Setup ====================
void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("\n=== WeSafe v1.2.0 Initializing ===");

  // GPIO init
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);

  // Create SD mutex before any task that touches the SD card
  sdMutex = xSemaphoreCreateMutex();
  if (sdMutex == NULL) {
    Serial.println("[ERROR] Failed to create SD mutex — halting");
    while (true) { delay(1000); }
  }

  // Hardware init — continue even if individual components fail
  if (!initCamera())     Serial.println("[WARN] Camera unavailable");
  if (!initSDCard())     Serial.println("[WARN] SD card unavailable");
  if (!initMicrophone()) Serial.println("[WARN] Microphone unavailable");

  initBLE();

  // Brief ready blink — 2 short pulses, silent confirmation
  ledBlink(2, 100, 100);

  // FreeRTOS tasks
  xTaskCreatePinnedToCore(Mic_Inference_Task, "Mic_Inference", 16384, NULL, 2, &Task_Mic_Inference, 0);
  xTaskCreatePinnedToCore(Camera_SD_Task,     "Camera_SD",     8192, NULL, 1, &Task_Camera_SD,     1);
  xTaskCreatePinnedToCore(Comms_Task,         "Comms",         8192, NULL, 1, &Task_Comms,         1);

  Serial.println("=== WeSafe Ready — Normal Mode ===");
}

void loop() {
  // All work is in FreeRTOS tasks
  delay(1000);
}

// ==================== LED Helper ====================
void ledBlink(int times, int onMs, int offMs) {
  for (int i = 0; i < times; i++) {
    digitalWrite(LED_PIN, HIGH);
    delay(onMs);
    digitalWrite(LED_PIN, LOW);
    if (i < times - 1) delay(offMs);
  }
}

// ==================== Camera Init ====================
bool initCamera() {
  camera_config_t config;
  config.ledc_channel  = LEDC_CHANNEL_0;
  config.ledc_timer    = LEDC_TIMER_0;
  config.pin_d0        = Y2_GPIO_NUM;
  config.pin_d1        = Y3_GPIO_NUM;
  config.pin_d2        = Y4_GPIO_NUM;
  config.pin_d3        = Y5_GPIO_NUM;
  config.pin_d4        = Y6_GPIO_NUM;
  config.pin_d5        = Y7_GPIO_NUM;
  config.pin_d6        = Y8_GPIO_NUM;
  config.pin_d7        = Y9_GPIO_NUM;
  config.pin_xclk      = XCLK_GPIO_NUM;
  config.pin_pclk      = PCLK_GPIO_NUM;
  config.pin_vsync     = VSYNC_GPIO_NUM;
  config.pin_href      = HREF_GPIO_NUM;
  config.pin_sscb_sda  = SIOD_GPIO_NUM;
  config.pin_sscb_scl  = SIOC_GPIO_NUM;
  config.pin_pwdn      = PWDN_GPIO_NUM;
  config.pin_reset     = RESET_GPIO_NUM;
  config.xclk_freq_hz  = 20000000;
  config.frame_size    = FRAMESIZE_VGA;
  config.pixel_format  = PIXFORMAT_JPEG;
  config.grab_mode     = CAMERA_GRAB_LATEST;
  config.jpeg_quality  = 12;

  // Use PSRAM if available (requires Tools > PSRAM: OPI PSRAM in Arduino IDE)
  // Fall back to DRAM with single buffer if PSRAM is not enabled
  if (psramFound()) {
    config.fb_location = CAMERA_FB_IN_PSRAM;
    config.fb_count    = 2;
    Serial.println("[CAMERA] PSRAM found — using PSRAM frame buffer");
  } else {
    config.fb_location = CAMERA_FB_IN_DRAM;
    config.fb_count    = 1;
    // Reduce resolution to fit in DRAM
    config.frame_size  = FRAMESIZE_QVGA;  // 320x240 — fits in DRAM
    Serial.println("[CAMERA] No PSRAM — using DRAM, reduced to QVGA");
    Serial.println("[CAMERA] TIP: Enable PSRAM in Arduino IDE: Tools > PSRAM > OPI PSRAM");
  }

  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("[CAMERA] Init failed: 0x%x\n", err);
    return false;
  }
  Serial.println("[CAMERA] Initialized");
  return true;
}

// ==================== SD Card Init ====================
bool initSDCard() {
  if (!SD.begin(SD_CS_PIN)) {
    Serial.println("[SD] Mount failed");
    return false;
  }
  if (SD.cardType() == CARD_NONE) {
    Serial.println("[SD] No card detected");
    return false;
  }
  Serial.printf("[SD] Ready — %lluMB\n", SD.cardSize() / (1024 * 1024));
  return true;
}

// ==================== Microphone Init ====================
bool initMicrophone() {
  // arduino-esp32 v3.x ESP_I2S.h API — confirmed working on XIAO ESP32-S3 Sense
  // (verified in wesafe_kws_test sketch before integrating here)
  I2S_MIC.setPinsPdmRx(42, 41);   // CLK=GPIO42, DATA=GPIO41
  if (!I2S_MIC.begin(I2S_MODE_PDM_RX,
                     EI_CLASSIFIER_FREQUENCY,   // 16000 Hz
                     I2S_DATA_BIT_WIDTH_16BIT,
                     I2S_SLOT_MODE_MONO)) {
    Serial.println("[MIC] Init failed");
    return false;
  }
  Serial.println("[MIC] Initialized (PDM, 16kHz, GPIO42=CLK, GPIO41=DATA)");
  return true;
}

// ==================== BLE Init ====================
void initBLE() {
  BLEDevice::init("WeSafe_ESP32");

  pServer = BLEDevice::createServer();
  pServer->setCallbacks(new MyServerCallbacks());

  BLEService *pService = pServer->createService(SERVICE_UUID);

  // Panic characteristic — notify Android on trigger / cancel
  pPanicCharacteristic = pService->createCharacteristic(
    PANIC_CHAR_UUID,
    BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY
  );
  pPanicCharacteristic->addDescriptor(new BLE2902());
  pPanicCharacteristic->setValue("0");

  // WiFi SSID — written by Android
  pWiFiSSIDCharacteristic = pService->createCharacteristic(
    WIFI_SSID_CHAR_UUID,
    BLECharacteristic::PROPERTY_WRITE
  );
  pWiFiSSIDCharacteristic->setCallbacks(new WiFiCredentialsCallback());

  // WiFi Password — written by Android
  pWiFiPassCharacteristic = pService->createCharacteristic(
    WIFI_PASS_CHAR_UUID,
    BLECharacteristic::PROPERTY_WRITE
  );
  pWiFiPassCharacteristic->setCallbacks(new WiFiCredentialsCallback());

  // Status characteristic — read by Android (battery, SD status, etc.)
  pStatusCharacteristic = pService->createCharacteristic(
    STATUS_CHAR_UUID,
    BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY
  );
  pStatusCharacteristic->addDescriptor(new BLE2902());
  pStatusCharacteristic->setValue("ready");

  pService->start();

  BLEAdvertising *pAdvertising = BLEDevice::getAdvertising();
  pAdvertising->addServiceUUID(SERVICE_UUID);
  pAdvertising->setScanResponse(true);
  BLEDevice::startAdvertising();

  Serial.println("[BLE] Advertising as WeSafe_ESP32");
}

// ==================== WiFi Connection ====================
void connectToWiFi() {
  if (wifiSSID.length() == 0) {
    Serial.println("[WIFI] No SSID — skipping");
    return;
  }
  Serial.println("[WIFI] Connecting to hotspot...");
  WiFi.mode(WIFI_STA);
  WiFi.begin(wifiSSID.c_str(), wifiPassword.c_str());

  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    vTaskDelay(500 / portTICK_PERIOD_MS);
    attempts++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    androidServerIP = WiFi.gatewayIP().toString();
    Serial.println("[WIFI] Connected — Android IP: " + androidServerIP);
  } else {
    Serial.println("[WIFI] Connection failed");
  }
}

// ==================== Panic Trigger ====================
void triggerPanic() {
  if (panicMode) return;  // already in panic, ignore re-trigger
  panicMode  = true;
  cancelMode = false;

  Serial.println("[PANIC] Emergency triggered");

  // Single brief LED pulse — silent confirmation to user only
  digitalWrite(LED_PIN, HIGH);
  delay(150);
  digitalWrite(LED_PIN, LOW);

  // Notify Android via BLE
  if (deviceConnected) {
    pPanicCharacteristic->setValue("1");
    pPanicCharacteristic->notify();
    Serial.println("[BLE] Panic notification sent");
  } else {
    Serial.println("[BLE] No phone connected — notification not sent");
    // Future: trigger local buzzer here
  }

  pStatusCharacteristic->setValue("panic");
  if (deviceConnected) pStatusCharacteristic->notify();
}

// ==================== Cancel / All-Clear ====================
void triggerCancel() {
  if (!panicMode) return;
  panicMode  = false;
  cancelMode = true;

  // Reset WiFi state
  if (WiFi.status() == WL_CONNECTED) WiFi.disconnect();
  wifiSSID        = "";
  wifiPassword    = "";
  androidServerIP = "";
  burstCounter    = 0;  // reset so next emergency starts from burst_0001

  Serial.println("[CANCEL] All-clear triggered");

  // Two quick blinks — user confirmation
  ledBlink(2, 150, 150);

  // Notify Android
  if (deviceConnected) {
    pPanicCharacteristic->setValue("0");
    pPanicCharacteristic->notify();
    Serial.println("[BLE] Cancel notification sent");
  }

  pStatusCharacteristic->setValue("ready");
  if (deviceConnected) pStatusCharacteristic->notify();

  cancelMode = false;
}

// ==================== Task: Mic + Button (Core 0) ====================
void Mic_Inference_Task(void *pvParameters) {
  Serial.println("[TASK] Mic_Inference started on Core 0");

  uint32_t buttonPressStart = 0;
  bool     buttonHeld       = false;

#if USE_EDGE_IMPULSE
  // Initialise continuous KWS — allocates double-buffer and starts capture task
  if (!kws_init()) {
    Serial.println("[KWS] Init failed — running button-only mode");
  } else {
    run_classifier_init();  // reset sliding window state
    Serial.println("[KWS] Continuous inference started — listening for 'help'");
  }

  // Warm-up: skip first N slices so the sliding window fills before we trust results
  int warmup_slices = EI_CLASSIFIER_SLICES_PER_MODEL_WINDOW;
#endif

  while (1) {

#if USE_EDGE_IMPULSE
    // Wait for a new audio slice from the capture task
    if (kws_inference.buf_ready == 1) {
      kws_inference.buf_ready = 0;

      signal_t signal;
      signal.total_length = EI_CLASSIFIER_SLICE_SIZE;
      signal.get_data     = &kws_get_data;

      ei_impulse_result_t result = {0};
      EI_IMPULSE_ERROR err = run_classifier_continuous(&signal, &result, false);

      if (err == EI_IMPULSE_OK) {
        // Skip results during warm-up
        if (warmup_slices > 0) {
          warmup_slices--;
        } else {
          // Print all label scores so you can monitor in Serial Monitor
          // Edge Impulse sorts labels alphabetically: help=0, noise=1, silence=2
          Serial.print("[KWS] ");
          float help_conf = 0.0f;
          for (size_t ix = 0; ix < EI_CLASSIFIER_LABEL_COUNT; ix++) {
            Serial.printf("%s=%.2f ", result.classification[ix].label,
                                     result.classification[ix].value);
            if (strcmp(result.classification[ix].label, "help") == 0) {
              help_conf = result.classification[ix].value;
            }
          }
          Serial.println();

          if (help_conf > EI_CLASSIFIER_THRESHOLD) {
            Serial.printf("[KWS] *** 'help help' detected — confidence %.2f ***\n", help_conf);
            triggerPanic();
            // Skip ~3 seconds of slices after trigger to avoid re-triggering
            warmup_slices = (int)(3.0f * 16000.0f / EI_CLASSIFIER_SLICE_SIZE);
          }
        }
      } else {
        Serial.printf("[KWS] run_classifier_continuous error: %d\n", err);
      }
    }
#else
    vTaskDelay(10 / portTICK_PERIOD_MS);
#endif

    // ── Button: short press = panic, long press (3s) = cancel ────────────────
    int buttonState = digitalRead(BUTTON_PIN);

    if (buttonState == LOW) {
      if (!buttonHeld) {
        buttonHeld       = true;
        buttonPressStart = millis();
      } else {
        uint32_t heldMs = millis() - buttonPressStart;
        if (heldMs >= BUTTON_LONG_PRESS_MS && !cancelMode) {
          Serial.println("[BUTTON] Long press — all-clear");
          triggerCancel();
          while (digitalRead(BUTTON_PIN) == LOW) vTaskDelay(50 / portTICK_PERIOD_MS);
          buttonHeld = false;
        }
      }
    } else {
      if (buttonHeld) {
        uint32_t heldMs = millis() - buttonPressStart;
        if (heldMs >= BUTTON_DEBOUNCE_MS && heldMs < BUTTON_LONG_PRESS_MS) {
          Serial.println("[BUTTON] Short press — panic");
          triggerPanic();
        }
        buttonHeld = false;
      }
    }

    vTaskDelay(10 / portTICK_PERIOD_MS);
  }
}

// ── KWS: initialise double-buffer and start capture task ─────────────────────
#if USE_EDGE_IMPULSE
bool kws_init() {
  uint32_t n = EI_CLASSIFIER_SLICE_SIZE;  // 8000 samples = 500ms

  kws_inference.buffers[0] = (int16_t *)malloc(n * sizeof(int16_t));
  if (!kws_inference.buffers[0]) return false;

  kws_inference.buffers[1] = (int16_t *)malloc(n * sizeof(int16_t));
  if (!kws_inference.buffers[1]) { free(kws_inference.buffers[0]); return false; }

  kws_inference.buf_select = 0;
  kws_inference.buf_count  = 0;
  kws_inference.n_samples  = n;
  kws_inference.buf_ready  = 0;
  kws_record_status        = true;

  // Pin to Core 1 — ESP_I2S driver runs on Core 1
  // 32KB stack — required for stable I2S reads (confirmed in test sketch)
  xTaskCreatePinnedToCore(kws_capture_task, "KWS_Capture",
                          1024 * 32, NULL, 10, &Task_KWS_Capture, 1);
  return true;
}

void kws_deinit() {
  kws_record_status = false;
  vTaskDelay(300 / portTICK_PERIOD_MS);
  free(kws_inference.buffers[0]);
  free(kws_inference.buffers[1]);
}

// Capture task — reads I2S via ESP_I2S.h API (confirmed working)
static void kws_capture_task(void *arg) {
  const uint32_t chunk = 2048;  // samples per read
  int16_t buf[chunk];

  while (kws_record_status) {
    size_t bytes = I2S_MIC.readBytes((char*)buf, chunk * sizeof(int16_t));

    if (bytes == 0) {
      vTaskDelay(1 / portTICK_PERIOD_MS);
      continue;
    }

    uint32_t samples = bytes / 2;

    // 8× gain — matches Seeed official example for this mic
    for (uint32_t i = 0; i < samples; i++) {
      int32_t s = (int32_t)buf[i] * 8;
      if (s >  32767) s =  32767;
      if (s < -32768) s = -32768;
      buf[i] = (int16_t)s;
    }

    // Fill double-buffer, signal inference task when slice is full
    for (uint32_t i = 0; i < samples; i++) {
      kws_inference.buffers[kws_inference.buf_select][kws_inference.buf_count++] = buf[i];
      if (kws_inference.buf_count >= kws_inference.n_samples) {
        kws_inference.buf_select ^= 1;
        kws_inference.buf_count   = 0;
        kws_inference.buf_ready   = 1;
      }
    }
  }
  vTaskDelete(NULL);
}

// Edge Impulse signal callback
static int kws_get_data(size_t offset, size_t length, float *out_ptr) {
  numpy::int16_to_float(
    &kws_inference.buffers[kws_inference.buf_select ^ 1][offset],
    out_ptr, length
  );
  return 0;
}
#endif

// ==================== Task: Camera + SD (Core 1) ====================
void Camera_SD_Task(void *pvParameters) {
  Serial.println("[TASK] Camera_SD started on Core 1");

  bool lastPanicMode = false;

  while (1) {
    bool currentPanic = panicMode;

    // Detect mode transition — drain stale DMA frames so the camera
    // starts fresh and doesn't immediately overflow the new mode's buffer
    if (currentPanic != lastPanicMode) {
      drainCameraFrameBuffers();
      lastPanicMode = currentPanic;
    }

    if (!currentPanic) {
      // Normal mode: rolling 50-frame buffer, 30s interval — passive dashcam
      captureAndSaveRolling();
      vTaskDelay(30000 / portTICK_PERIOD_MS);
    } else {
      // Panic mode: continuous burst, unique filenames, no overwriting
      captureAndSendBurst();
      vTaskDelay(500 / portTICK_PERIOD_MS);
    }
  }
}

// ==================== Task: Comms (Core 1) ====================
void Comms_Task(void *pvParameters) {
  Serial.println("[TASK] Comms started on Core 1");
  bool wifiConnectAttempted = false;

  while (1) {
    if (panicMode) {
      if (!wifiConnectAttempted && wifiSSID.length() > 0 && wifiPassword.length() > 0) {
        wifiConnectAttempted = true;
        connectToWiFi();
      }
      if (WiFi.status() == WL_CONNECTED) {
        uploadPhotosToAndroid();
        vTaskDelay(5000 / portTICK_PERIOD_MS);
      } else if (wifiConnectAttempted) {
        Serial.println("[COMMS] WiFi not connected — retrying");
        wifiConnectAttempted = false;
        vTaskDelay(5000 / portTICK_PERIOD_MS);
      }
    } else {
      // Not in panic — reset WiFi attempt flag for next emergency
      wifiConnectAttempted = false;
    }
    vTaskDelay(1000 / portTICK_PERIOD_MS);
  }
}

// ==================== Camera: Rolling Buffer ====================
// Copy JPEG to heap and return the DMA frame buffer immediately.
// SD writes can take 50ms+ on a VGA JPEG; the camera runs at ~30fps (33ms/frame).
// Holding the DMA buffer longer than one frame period causes FB-OVF.
void captureAndSaveRolling() {
  camera_fb_t *fb = esp_camera_fb_get();
  if (!fb) return;

  // Copy to heap so we can return the DMA slot before the slow SD write
  size_t jpegLen = fb->len;
  uint8_t *jpegBuf = (uint8_t *)malloc(jpegLen);
  if (jpegBuf) {
    memcpy(jpegBuf, fb->buf, jpegLen);
  }
  esp_camera_fb_return(fb);  // ← return DMA slot immediately

  if (jpegBuf) {
    String filename = "/roll_" + String((imageCounter % 50) + 1) + ".jpg";
    writeFile(SD, filename.c_str(), jpegBuf, jpegLen);
    imageCounter++;
    free(jpegBuf);
  }
}

// ==================== Drain stale camera DMA frames ====================
// Called on mode transitions (normal→panic, panic→normal).
// The camera DMA keeps filling frame buffers regardless of whether the
// application is consuming them. After a 30s idle window in normal mode,
// or after a burst session, up to fb_count stale frames may be queued.
// Returning them immediately prevents FB-OVF on the next capture.
void drainCameraFrameBuffers() {
  for (int i = 0; i < 4; i++) {
    camera_fb_t *fb = esp_camera_fb_get();
    if (!fb) break;
    esp_camera_fb_return(fb);
  }
  Serial.println("[CAMERA] Frame buffer drained");
}

// ==================== Camera: Burst Mode (panic — no overwriting) ====================
// Each burst photo gets a unique sequential filename: /burst_0001.jpg, /burst_0002.jpg …
// These are NEVER overwritten. The SD card fills up only if panic lasts a very long time.
//
// IMPORTANT: esp_camera_fb_return() is called as soon as the JPEG data is no longer
// needed — before any SD write — so the DMA slot is freed immediately and FB-OVF
// is avoided even when the SD write is slow.
void captureAndSendBurst() {
  camera_fb_t *fb = esp_camera_fb_get();
  if (!fb) return;

  burstCounter++;
  char burstName[32];
  snprintf(burstName, sizeof(burstName), "burst_%04d.jpg", burstCounter);

  if (WiFi.status() == WL_CONNECTED && androidServerIP.length() > 0) {
    // ── Copy frame to heap so we can return the DMA buffer immediately ──
    size_t jpegLen = fb->len;
    uint8_t *jpegBuf = (uint8_t *)malloc(jpegLen);
    if (jpegBuf) {
      memcpy(jpegBuf, fb->buf, jpegLen);
    }
    esp_camera_fb_return(fb);  // ← return DMA slot BEFORE network I/O
    fb = nullptr;

    if (jpegBuf) {
      String serverURL = "http://" + androidServerIP + ":8080/upload";
      HTTPClient http;
      http.begin(serverURL);
      http.addHeader("Content-Type", "image/jpeg");
      http.addHeader("X-Filename", String(burstName));
      int code = http.POST(jpegBuf, jpegLen);
      http.end();

      if (code > 0) {
        Serial.printf("[BURST] Sent %s → HTTP %d\n", burstName, code);
      } else {
        // HTTP failed — save to SD as fallback so evidence is not lost
        Serial.printf("[BURST] Send failed (%s) — saving to SD\n", http.errorToString(code).c_str());
        writeFile(SD, (String("/") + burstName).c_str(), jpegBuf, jpegLen);
      }
      free(jpegBuf);
    }
  } else {
    // ── WiFi not ready yet — copy to heap, return DMA, then write SD ──
    size_t jpegLen = fb->len;
    uint8_t *jpegBuf = (uint8_t *)malloc(jpegLen);
    if (jpegBuf) {
      memcpy(jpegBuf, fb->buf, jpegLen);
    }
    esp_camera_fb_return(fb);  // ← return DMA slot BEFORE SD write
    fb = nullptr;

    if (jpegBuf) {
      writeFile(SD, (String("/") + burstName).c_str(), jpegBuf, jpegLen);
      Serial.printf("[BURST] WiFi not ready — saved %s to SD\n", burstName);
      free(jpegBuf);
    } else {
      Serial.printf("[BURST] malloc failed — frame %s dropped\n", burstName);
    }
  }
}

// ==================== SD: Write File (mutex-protected) ====================
// Timeout raised to 5000ms (was 2000ms): during panic mode, uploadPhotosToAndroid()
// holds the mutex while reading pre-incident roll_*.jpg files. The burst task
// needs to wait for that to finish before it can write its fallback frame.
void writeFile(fs::FS &fs, const char *path, uint8_t *data, size_t len) {
  if (xSemaphoreTake(sdMutex, pdMS_TO_TICKS(5000)) != pdTRUE) {
    Serial.println("[SD] Mutex timeout on write — skipping");
    return;
  }
  File file = fs.open(path, FILE_WRITE);
  if (file) {
    file.write(data, len);
    file.close();
  }
  xSemaphoreGive(sdMutex);
}

// ==================== Upload Pre-incident Photos to Android ====================
//
// Strategy: build the complete filename list while holding the mutex once,
// then release the mutex and upload each file individually.
// This avoids the fragile "re-open root and skip by count" pattern.
//
void uploadPhotosToAndroid() {
  if (androidServerIP.length() == 0) return;

  // ── Phase 1: collect filenames (mutex held briefly) ──────────────────────
  std::vector<String> filesToUpload;
  filesToUpload.reserve(50);  // rolling buffer is max 50 files

  if (xSemaphoreTake(sdMutex, pdMS_TO_TICKS(5000)) != pdTRUE) {
    Serial.println("[UPLOAD] Mutex timeout building file list — skipping");
    return;
  }

  File root = SD.open("/");
  if (root) {
    File f = root.openNextFile();
    while (f) {
      String fname = String(f.name());
      if (!f.isDirectory() && fname.startsWith("roll_")) {
        filesToUpload.push_back("/" + fname);
      }
      f.close();
      f = root.openNextFile();
    }
    root.close();
  }
  xSemaphoreGive(sdMutex);

  if (filesToUpload.empty()) {
    Serial.println("[UPLOAD] No pre-incident photos found");
    return;
  }

  Serial.printf("[UPLOAD] Found %d pre-incident photos — uploading\n", filesToUpload.size());

  // ── Phase 2: upload each file (mutex acquired per-file inside uploadSinglePhoto) ──
  int successCount = 0;
  for (const String &path : filesToUpload) {
    if (WiFi.status() != WL_CONNECTED) {
      Serial.println("[UPLOAD] WiFi lost mid-upload — stopping");
      break;
    }
    uploadSinglePhoto(path);
    successCount++;
    vTaskDelay(100 / portTICK_PERIOD_MS);  // small yield between uploads
  }

  Serial.printf("[UPLOAD] Done — %d/%d photos uploaded\n", successCount, filesToUpload.size());
}

// ==================== Upload Single Photo ====================
void uploadSinglePhoto(const String &filename) {
  if (WiFi.status() != WL_CONNECTED) return;

  // Take mutex to read the file
  if (xSemaphoreTake(sdMutex, pdMS_TO_TICKS(3000)) != pdTRUE) return;

  File file = SD.open(filename);
  if (!file) {
    xSemaphoreGive(sdMutex);
    return;
  }

  size_t fileSize = file.size();
  if (fileSize == 0) {
    file.close();
    xSemaphoreGive(sdMutex);
    return;
  }

  // Allocate buffer with null check
  uint8_t *buffer = (uint8_t *)malloc(fileSize);
  if (buffer == nullptr) {
    Serial.printf("[UPLOAD] malloc failed for %s (%d bytes) — skipping\n", filename.c_str(), fileSize);
    file.close();
    xSemaphoreGive(sdMutex);
    return;
  }

  file.read(buffer, fileSize);
  file.close();
  xSemaphoreGive(sdMutex);

  // HTTP POST outside the mutex
  HTTPClient http;
  String serverURL = "http://" + androidServerIP + ":8080/upload";
  http.begin(serverURL);
  http.addHeader("Content-Type", "image/jpeg");
  http.addHeader("X-Filename", filename.substring(filename.lastIndexOf('/') + 1));
  int code = http.POST(buffer, fileSize);
  if (code > 0) {
    Serial.printf("[UPLOAD] %s → HTTP %d\n", filename.c_str(), code);
  } else {
    Serial.printf("[UPLOAD] %s failed: %s\n", filename.c_str(), http.errorToString(code).c_str());
  }
  http.end();
  free(buffer);
}
