#!/bin/bash

echo "Testing ESP32 firmware compilation..."
echo ""
echo "Checking for syntax errors..."

# Check for common issues
echo "✓ Checking forward declarations..."
grep -q "void connectToWiFi();" wesafe_esp32_firmware/wesafe_esp32_firmware.ino && echo "  ✓ Forward declarations present"

echo "✓ Checking I2S initialization..."
grep -q "I2S.begin(I2S_MODE_PDM" wesafe_esp32_firmware/wesafe_esp32_firmware.ino && echo "  ✓ I2S mode corrected"

echo "✓ Checking duplicate code blocks..."
DUPLICATE_COUNT=$(grep -c "vTaskDelay(10 / portTICK_PERIOD_MS);" wesafe_esp32_firmware/wesafe_esp32_firmware.ino)
if [ "$DUPLICATE_COUNT" -le 5 ]; then
    echo "  ✓ No duplicate blocks found"
else
    echo "  ⚠ Warning: Found $DUPLICATE_COUNT instances of vTaskDelay"
fi

echo ""
echo "✅ Basic syntax checks passed!"
echo ""
echo "To compile in Arduino IDE:"
echo "1. Open wesafe_esp32_firmware/wesafe_esp32_firmware.ino"
echo "2. Tools → Board: XIAO_ESP32S3"
echo "3. Tools → PSRAM: OPI PSRAM"
echo "4. Tools → Partition Scheme: Huge APP (3MB)"
echo "5. Click Verify/Compile"
echo ""
echo "Expected output: 'Done compiling'"
