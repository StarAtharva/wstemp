/*
 * WeSafe KWS Test Sketch — arduino-esp32 v3.x
 * ============================================
 * Minimal test: microphone → Edge Impulse inference → Serial + LED.
 * NO camera, NO SD, NO BLE, NO WiFi.
 *
 * Hardware: Seeed Studio XIAO ESP32-S3 Sense
 *   Mic:  GPIO42 (CLK), GPIO41 (DATA)
 *   LED:  GPIO2  (onboard, active HIGH)
 *
 * Arduino IDE settings:
 *   Board:     XIAO_ESP32S3
 *   PSRAM:     OPI PSRAM
 *   Partition: Maximum APP (7.9MB No OTA/No FS)
 *   CPU:       240MHz (WiFi)
 *
 * Serial Monitor: 115200 baud
 *
 * Expected (quiet):   help=0.02  noise=0.05  silence=0.93
 * Expected (help help): help=0.7+  → LED blinks
 */

#define EIDSP_QUANTIZE_FILTERBANK 0
#include <WeSafe-KWS_inferencing.h>
#include <ESP_I2S.h>

// ── Config ────────────────────────────────────────────────────────────────────
#define LED_PIN        2
#define HELP_THRESHOLD 0.45f
#define MIC_GAIN       8      // multiply raw samples — 8x matches Seeed's example

// ── Globals ───────────────────────────────────────────────────────────────────
I2SClass I2S;

// Single inference buffer — holds one slice worth of samples
static int16_t  *inference_buf   = nullptr;
static uint32_t  inference_count = 0;
static uint32_t  inference_total = 0;
static volatile bool buf_ready   = false;

// I2S read staging buffer — filled by capture task
static int16_t   i2s_buf[2048];
static volatile bool capture_running = true;

// ── Capture task (Core 1) ─────────────────────────────────────────────────────
// Reads I2S continuously, fills inference_buf, sets buf_ready when slice full.
static void capture_task(void *arg) {
    while (capture_running) {
        // readBytes returns raw PCM bytes from the PDM mic
        size_t bytes = I2S.readBytes((char*)i2s_buf, sizeof(i2s_buf));

        if (bytes == 0) {
            delay(1);
            continue;
        }

        uint32_t samples = bytes / 2;

        for (uint32_t i = 0; i < samples; i++) {
            // Apply gain — PDM mic is quiet
            int32_t s = (int32_t)i2s_buf[i] * MIC_GAIN;
            if (s >  32767) s =  32767;
            if (s < -32768) s = -32768;

            inference_buf[inference_count++] = (int16_t)s;

            if (inference_count >= inference_total) {
                inference_count = 0;
                buf_ready = true;   // signal loop() that a slice is ready
            }
        }
    }
    vTaskDelete(NULL);
}

// ── EI signal callback ────────────────────────────────────────────────────────
static int get_signal_data(size_t offset, size_t length, float *out_ptr) {
    numpy::int16_to_float(inference_buf + offset, out_ptr, length);
    return 0;
}

// ── Setup ─────────────────────────────────────────────────────────────────────
void setup() {
    Serial.begin(115200);
    delay(1000);
    Serial.println("\n=== WeSafe KWS Test (ESP32-S3, arduino-esp32 v3.x) ===");

    pinMode(LED_PIN, OUTPUT);
    digitalWrite(LED_PIN, LOW);

    // Init PDM mic using ESP_I2S.h (arduino-esp32 v3.x API)
    I2S.setPinsPdmRx(42, 41);   // CLK=GPIO42, DATA=GPIO41
    if (!I2S.begin(I2S_MODE_PDM_RX,
                   EI_CLASSIFIER_FREQUENCY,      // 16000 Hz
                   I2S_DATA_BIT_WIDTH_16BIT,
                   I2S_SLOT_MODE_MONO)) {
        Serial.println("ERROR: I2S init failed");
        while (1) { delay(500); }
    }
    Serial.println("[MIC] PDM mic ready (GPIO42=CLK, GPIO41=DATA, 16kHz mono)");

    // Print model info
    Serial.printf("[MODEL] %d classes, %dms window, %dms slice, threshold=%.2f\n",
        EI_CLASSIFIER_LABEL_COUNT,
        EI_CLASSIFIER_RAW_SAMPLE_COUNT / 16,
        EI_CLASSIFIER_SLICE_SIZE / 16,
        HELP_THRESHOLD);
    for (int i = 0; i < EI_CLASSIFIER_LABEL_COUNT; i++) {
        Serial.printf("  [%d] %s\n", i, ei_classifier_inferencing_categories[i]);
    }

    // Allocate inference buffer (one slice)
    inference_total = EI_CLASSIFIER_SLICE_SIZE;
    inference_buf   = (int16_t*)malloc(inference_total * sizeof(int16_t));
    if (!inference_buf) {
        Serial.println("ERROR: malloc failed for inference buffer");
        while (1) { delay(500); }
    }
    memset(inference_buf, 0, inference_total * sizeof(int16_t));

    // Init EI continuous classifier
    run_classifier_init();

    // Start capture task on Core 1 with 32KB stack
    xTaskCreatePinnedToCore(capture_task, "Capture",
                            1024 * 32, NULL, 10, NULL, 1);

    Serial.println("\n[READY] Listening — say 'help help'");
    Serial.println("─────────────────────────────────────────");

    // 2 blinks = ready
    for (int i = 0; i < 2; i++) {
        digitalWrite(LED_PIN, HIGH); delay(100);
        digitalWrite(LED_PIN, LOW);  delay(100);
    }
}

// ── Main loop ─────────────────────────────────────────────────────────────────
void loop() {
    // Wait for capture task to fill one slice
    if (!buf_ready) {
        delay(1);
        return;
    }
    buf_ready = false;

    // Run continuous inference
    signal_t signal;
    signal.total_length = EI_CLASSIFIER_SLICE_SIZE;
    signal.get_data     = &get_signal_data;

    ei_impulse_result_t result = {0};
    EI_IMPULSE_ERROR err = run_classifier_continuous(&signal, &result, false);

    if (err != EI_IMPULSE_OK) {
        Serial.printf("[ERROR] classifier: %d\n", err);
        return;
    }

    // Print all scores
    Serial.print("[KWS] ");
    float help_conf = 0.0f;
    for (size_t ix = 0; ix < EI_CLASSIFIER_LABEL_COUNT; ix++) {
        Serial.printf("%s=%.2f  ",
            result.classification[ix].label,
            result.classification[ix].value);
        if (strcmp(result.classification[ix].label, "help") == 0) {
            help_conf = result.classification[ix].value;
        }
    }
    Serial.println();

    // Trigger
    if (help_conf > HELP_THRESHOLD) {
        Serial.printf("\n*** HELP HELP DETECTED (%.2f) ***\n\n", help_conf);
        for (int i = 0; i < 5; i++) {
            digitalWrite(LED_PIN, HIGH); delay(80);
            digitalWrite(LED_PIN, LOW);  delay(80);
        }
    }
}

#if !defined(EI_CLASSIFIER_SENSOR) || EI_CLASSIFIER_SENSOR != EI_CLASSIFIER_SENSOR_MICROPHONE
#error "Wrong model type — must be a microphone model"
#endif
