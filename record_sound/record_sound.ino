/*
 * record_sound.ino — WeSafe audio capture sketch
 * Hardware: XIAO ESP32-S3 Sense, PDM mic on GPIO42 (CLK) / GPIO41 (DATA)
 *
 * Streams raw 16kHz 16-bit mono PCM over serial at 921600 baud.
 * Used with tools/reocrder_arduino.py to capture training samples.
 *
 * CRITICAL: Every sample is written to serial, including silence (zero).
 * Dropping zero samples compresses the WAV timeline and produces training
 * data with different MFCC features than what the firmware sends to the
 * inference engine — the model will never trigger on real speech.
 *
 * DC offset is removed via a slow IIR high-pass (tau ~8ms) so the
 * baseline drift from the PDM mic doesn't eat into the dynamic range.
 * Gain is applied AFTER DC removal so it amplifies signal, not offset.
 */

#include <ESP_I2S.h>

I2SClass I2S;

#define SAMPLE_RATE   16000
#define VOLUME_GAIN   4      // 4× matches firmware inference gain
                             // Raise to 6 if recorded samples are too quiet
                             // (check with tools/reocrder_arduino.py level meter)

// Batch size: read this many samples per loop iteration.
// Larger = fewer Serial.write() calls = less overhead.
// Must be a power of 2. 128 samples = 8ms of audio.
#define BATCH_SAMPLES 128

static int32_t dcOffset = 0;  // IIR DC-removal accumulator (Q8 fixed-point)
static int16_t batch[BATCH_SAMPLES];

void setup() {
  Serial.begin(921600);
  delay(1000);

  I2S.setPinsPdmRx(42, 41);  // CLK=GPIO42, DATA=GPIO41

  if (!I2S.begin(I2S_MODE_PDM_RX, SAMPLE_RATE, I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO)) {
    // Flash LED rapidly to signal failure — no serial text after READY
    while (1) { delay(100); }
  }

  // Drain the first ~100ms of samples — PDM mic needs time to stabilise
  // and the first frames often contain startup transients
  uint32_t drainUntil = millis() + 100;
  while (millis() < drainUntil) { I2S.read(); }

  // Signal Python script that streaming is about to start
  Serial.println("READY");
}

void loop() {
  // Read a batch of samples
  for (int i = 0; i < BATCH_SAMPLES; i++) {
    int16_t raw = (int16_t)I2S.read();

    // DC offset removal — slow IIR high-pass, tau ≈ 8ms at 16kHz
    // dcOffset tracks the baseline; subtracting it centres the signal on zero.
    // Using Q8 fixed-point: dcOffset is 256× the true offset.
    dcOffset += ((int32_t)raw - (dcOffset >> 8));
    int16_t centred = raw - (int16_t)(dcOffset >> 8);

    // Apply gain and hard-clip to int16 range
    int32_t amplified = (int32_t)centred * VOLUME_GAIN;
    if (amplified >  32767) amplified =  32767;
    if (amplified < -32768) amplified = -32768;

    // Write ALL samples — including silence (zero).
    // Dropping zeros shifts sample timing and breaks MFCC features.
    batch[i] = (int16_t)amplified;
  }

  // Send the whole batch in one write — much faster than per-sample writes
  Serial.write((uint8_t*)batch, BATCH_SAMPLES * 2);
}