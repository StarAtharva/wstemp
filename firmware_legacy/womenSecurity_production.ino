#include <WiFi.h>
#include <WiFiClientSecure.h>
#include "esp_camera.h"
#include <SD_MMC.h>
#include <HTTPClient.h>
#include "soc/rtc_cntl_reg.h"
#include "Base64.h"

const char* ssid = "Pixel 6";
const char* password = "password";
const char* myDomain = "script.google.com";

String myScript = "/macros/s/AKfycbym88yKarOaT-pWLYz5wWyedo76VekvnFSTB4bGzPN1epIGIfmcNceRgn7mol4kuFIc/exec";
String myFoldername = "foldername=cam4"; // the name entered here will be subfolder of "womenSecurity" folder on drive
String mimeType = "&mimetype=image/jpeg";
String myImage = "&data=";

// important parameters
const int CAPTURE_DELAY = 15000; // interval to capture next image
const int BUTTON_PIN = 13;
const int MAX_PHOTO_COUNT = 6;
const int MAX_WAITING_TIME = 20000;

int buttonState = 0;
int imageCount = 1;
int waitingTime = MAX_WAITING_TIME;
const int LED_FLASH_PIN = 4;

struct CameraConfig {
  ledc_channel_t ledc_channel;
  ledc_timer_t ledc_timer;
  int pin_d0;
  int pin_d1;
  int pin_d2;
  int pin_d3;
  int pin_d4;
  int pin_d5;
  int pin_d6;
  int pin_d7;
  int pin_xclk;
  int pin_pclk;
  int pin_vsync;
  int pin_href;
  int pin_sscb_sda;
  int pin_sscb_scl;
  int pin_pwdn;
  int pin_reset;
  int xclk_freq_hz;
  pixformat_t pixel_format;
  framesize_t frame_size;
  int jpeg_quality;
  int fb_count;
};

CameraConfig cameraConfig = {
  .ledc_channel = LEDC_CHANNEL_0,
  .ledc_timer = LEDC_TIMER_0,
  .pin_d0 = 5,
  .pin_d1 = 18,
  .pin_d2 = 19,
  .pin_d3 = 21,
  .pin_d4 = 36,
  .pin_d5 = 39,
  .pin_d6 = 34,
  .pin_d7 = 35,
  .pin_xclk = 0,
  .pin_pclk = 22,
  .pin_vsync = 25,
  .pin_href = 23,
  .pin_sscb_sda = 26,
  .pin_sscb_scl = 27,
  .pin_pwdn = 32,
  .pin_reset = -1,
  .xclk_freq_hz = 20000000,
  .pixel_format = PIXFORMAT_JPEG,
  .frame_size = FRAMESIZE_VGA,
  .jpeg_quality = 10,
  .fb_count = 1
};

void setup() {
  WRITE_PERI_REG(RTC_CNTL_BROWN_OUT_REG, 0);
  Serial.begin(115200);
  delay(10);

  WiFi.mode(WIFI_STA);

  Serial.println("");
  Serial.print("Connecting to ");
  Serial.println(ssid);
  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    Serial.print(".");
    delay(500);
  }

  Serial.println("");
  Serial.println("STAIP address: ");
  Serial.println(WiFi.localIP());

  Serial.println("");

  camera_config_t config;
  config.ledc_channel = cameraConfig.ledc_channel;
  config.ledc_timer = cameraConfig.ledc_timer;
  config.pin_d0 = cameraConfig.pin_d0;
  config.pin_d1 = cameraConfig.pin_d1;
  config.pin_d2 = cameraConfig.pin_d2;
  config.pin_d3 = cameraConfig.pin_d3;
  config.pin_d4 = cameraConfig.pin_d4;
  config.pin_d5 = cameraConfig.pin_d5;
  config.pin_d6 = cameraConfig.pin_d6;
  config.pin_d7 = cameraConfig.pin_d7;
  config.pin_xclk = cameraConfig.pin_xclk;
  config.pin_pclk = cameraConfig.pin_pclk;
  config.pin_vsync = cameraConfig.pin_vsync;
  config.pin_href = cameraConfig.pin_href;
  config.pin_sscb_sda = cameraConfig.pin_sscb_sda;
  config.pin_sscb_scl = cameraConfig.pin_sscb_scl;
  config.pin_pwdn = cameraConfig.pin_pwdn;
  config.pin_reset = cameraConfig.pin_reset;
  config.xclk_freq_hz = cameraConfig.xclk_freq_hz;
  config.pixel_format = cameraConfig.pixel_format;
  config.frame_size = cameraConfig.frame_size;
  config.jpeg_quality = cameraConfig.jpeg_quality;
  config.fb_count = cameraConfig.fb_count;

  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed with error 0x%x", err);
    delay(1000);
    ESP.restart();
  }

  sensor_t *s = esp_camera_sensor_get();
  s->set_vflip(s, true);

  pinMode(LED_FLASH_PIN, OUTPUT);
  digitalWrite(LED_FLASH_PIN, LOW);
  gpio_hold_en(GPIO_NUM_4);

  if (!SD_MMC.begin("/root", true, false, SDMMC_FREQ_DEFAULT)) {
    Serial.println("SD card initialization failed");
    return;
  }

  pinMode(BUTTON_PIN, INPUT_PULLDOWN);
}

void loop() {
  buttonState = digitalRead(BUTTON_PIN);
  if (buttonState == LOW) {
    Serial.println("Button pressed: preparing upload");
    uploadPhotoToGoogleDrive();
  } else {
    Serial.println("No Button pressed: Capturing photos");
    captureAndSavePhotos();
    delay(CAPTURE_DELAY);
  }
}

void captureAndSavePhotos() {
  camera_fb_t * fb = esp_camera_fb_get();
  if (!fb) {
    Serial.println("Camera capture failed");
    delay(1000);
    ESP.restart();
    return;
  }

  String imageName = String(imageCount) + ".jpg";
  File file = SD_MMC.open("/" + imageName, FILE_WRITE);
  if (!file) {
    Serial.println("Failed to open file");
    return;
  }

  file.write(fb->buf, fb->len);
  file.close();
  esp_camera_fb_return(fb);

  Serial.println("Photo " + imageName + " saved to SD card ");

  imageCount++;
  if (imageCount == (MAX_PHOTO_COUNT + 1)) {
    imageCount = 1;
  }
}

void uploadPhotoToGoogleDrive() {
  Serial.println("Connecting to " + String(myDomain));
  WiFiClientSecure client;
  client.setInsecure(); // connection over http to skip certificate validation

  if (client.connect(myDomain, 443)) {
    Serial.println("Connection successful");

    for (int i = 1; i <= MAX_PHOTO_COUNT; i++) {
  String filename = "/" + String(i) + ".jpg";
  File photoFile = SD_MMC.open(filename, FILE_READ);

    if (!photoFile) {
  Serial.println("Failed to open photo file: " + filename);
  return; // handle error appropriately
    }
  String imageFile = "";

  char input[3];
  char output[base64_enc_len(3)];

  while (photoFile.available()) {
      // Read 3 bytes at a time from the file
      for (int i = 0; i < 3; i++) {
          if (photoFile.available()) {
              input[i] = photoFile.read();
          } else {
              // If the file has less than 3 bytes remaining, pad with zeros
              input[i] = 0;
          }
      }

      // Encode the 3 bytes and append to imageFile
      base64_encode(output, input, 3);
      imageFile +=  urlencode(String(output));
  }


  // Encode the entire image data
  String encodedImage = imageFile;

  String Data = myFoldername + mimeType + myImage;
  Serial.println("Sending images to Google Drive.");

  client.println("POST " + myScript + " HTTP/1.1");
  client.println("Host: " + String(myDomain));
  client.println("Content-Length: " + String(Data.length()+imageFile.length()));
  client.println("Content-Type: application/x-www-form-urlencoded");
  client.println();
  client.print(Data);

  int Index;
  for (Index = 0; Index < imageFile.length(); Index = Index+1000) {
    client.print(imageFile.substring(Index, Index+1000));
  }

  Serial.println("Waiting for response.");
  long int StartTime = millis();
  while (!client.available()) {
    Serial.print(".");
    delay(100);
    if ((StartTime + waitingTime) < millis()) {
      Serial.println();
      Serial.println("No response.");
      break;
    }
  }
  Serial.println();
  while (client.available()) {
    Serial.print(char(client.read()));
  }
}
  } else {
    Serial.println("Error connecting to " + String(myDomain));
  }
  client.stop();
}

String urlencode(String str) {
  String encodedString="";
  char c;
  char code0;
  char code1;
  char code2;
  for (int i = 0; i < str.length(); i++) {
    c = str.charAt(i);
    if (c == ' ') {
      encodedString += '+';
    } else if (isalnum(c)) {
      encodedString += c;
    } else {
      code1 = (c & 0xf) + '0';
      if ((c & 0xf) > 9) {
        code1 = (c & 0xf) - 10 + 'A';
      }
      c = (c >> 4) & 0xf;
      code0 = c + '0';
      if (c > 9) {
        code0 = c - 10 + 'A';
      }
      code2 = '\0';
      encodedString += '%';
      encodedString += code0;
      encodedString += code1;
    }
    yield();
  }
  return encodedString;
}
