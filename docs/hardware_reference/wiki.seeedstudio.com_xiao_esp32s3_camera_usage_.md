---
url: "https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/"
title: "Camera Usage for Sense Version | Seeed Studio Wiki"
---

[Skip to main content](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#__docusaurus_skipToContent_fallback)

Collaborate with Seeed - [Creator](https://www.seeedstudio.com/blog/affiliate-program/), [Ranger](https://www.seeedstudio.com/ranger-program/), or [Contributor](https://wiki.seeedstudio.com/contributors/), there is always a role ideal for you!

On this page

tip

The content of this tutorial is only applicable to Seeed Studio XIAO ESP32S3 Sense.

In this tutorial, we will walk you through using the camera module on the XIAO ESP32S3 Sense. This tutorial is divided into the following parts, first, we will explain the camera function provided by ESP32 and its functions. Secondly, we will bring you how to use the camera in two dimensions: taking pictures and recording videos, and finally, we will create some interesting projects around taking pictures and recording videos.

| Seeed Studio XIAO ESP32S3 Sense |
| --- |
| ![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/xiaoesp32s3sense.jpg) |
| [**Get One Now 🖱️**](https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html) |

## Getting Started [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#getting-started "Direct link to Getting Started")

This tutorial may involve the use of microSD card, camera, antenna, etc. Please prepare the following materials and install them correctly according to your project needs.

#### Installation of antenna [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#installation-of-antenna "Direct link to Installation of antenna")

On the bottom left of the front of XIAO ESP32S3, there is a separate "WiFi/BT Antenna Connector". In order to get better WiFi/Bluetooth signal, you need to take out the antenna inside the package and install it on the connector.

There is a little trick to the installation of the antenna, if you press down hard on it directly, you will find it very difficult to press and your fingers will hurt! The correct way to install the antenna is to put one side of the antenna connector into the connector block first, then press down a little on the other side, and the antenna will be installed.

![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/5.gif)

### Installation of expansion boards (for Sense) [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#installation-of-expansion-boards-for-sense "Direct link to Installation of expansion boards (for Sense)")

Installing the expansion board is very simple, you just need to align the connector on the expansion board with the B2B connector on the XIAO ESP32S3, press it hard and hear a "click", the installation is complete.

![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/61.gif)

We now have a new fully XIAO ESP32S3 Sense-compatible powerful camera, the OV5640, on our shelves, and if you purchase it, you can replace the camera to use it.

![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/ov5640.gif)

[**Get One Now 🖱️**](https://www.seeedstudio.com/OV5640-Camera-for-XIAO-ESP32S3-Sense-With-Heat-Sink-p-5739.html)

If you need to know the detailed parameter information of ov5640, you can refer to the following chart.

![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/datasheet.png)

tip

All the programs about cameras in the Wiki are compatible with both OV5640 and OV2640 cameras.

### Prepare the microSD card [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#prepare-the-microsd-card "Direct link to Prepare the microSD card")

XIAO ESP32S3 Sense supports microSD cards up to **32GB**, so if you are ready to buy a microSD card for XIAO, please refer to this specification. And format the microSD card to **FAT32** format before using the microSD card.

![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/67.png)

After formatting, you can insert the microSD card into the microSD card slot. Please note the direction of insertion, the side with the gold finger should face inward.

![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/66.jpg)

### Camera slot circuit design for expansion boards [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#camera-slot-circuit-design-for-expansion-boards "Direct link to Camera slot circuit design for expansion boards")

The XIAO ESP32S3 Sense card slot occupies 14 GPIOs of the ESP32-S3, and the pin details of the occupancy are shown in the table below.

| ESP32-S3 GPIO | Camera | ESP32-S3 GPIO | Camera |
| :-: | :-: | :-: | :-: |
| GPIO10 | XMCLK | GPIO11 | DVP\_Y8 |
| GPIO12 | DVP\_Y7 | GPIO13 | DVP\_PCLK |
| GPIO14 | DVP\_Y6 | GPIO15 | DVP\_Y2 |
| GPIO16 | DVP\_Y5 | GPIO17 | DVP\_Y3 |
| GPIO18 | DVP\_Y4 | GPIO38 | DVP\_VSYNC |
| GPIO39 | CAM\_SCL | GPIO40 | CAM\_SDA |
| GPIO47 | DVP\_HREF | GPIO48 | DVP\_Y9 |

### Turn on the PSRAM option [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#turn-on-the-psram-option "Direct link to Turn on the PSRAM option")

The PSRAM of ESP32 refers to the external PSRAM (Pseudo Static Random Access Memory) on the ESP32 chip, which provides additional memory space to increase the available memory of the ESP32 system. In the ESP32 system, PSRAM has the following main uses:

1. Extending the available RAM: The built-in RAM of ESP32 is limited, especially for some applications that need a lot of memory, such as image processing, audio processing, etc., the built-in RAM may not be enough. By using PSRAM, the available RAM of ESP32 can be extended to meet the needs of these applications.

2. Accelerated memory access: Since PSRAM is external memory, the access speed is slower than the internal RAM, however it can be used as a cache or temporary memory to accelerate memory access and data processing.

3. Storage buffers: For applications that require large buffers, such as network buffers, audio buffers, etc., PSRAM can provide enough storage space to avoid out-of-memory situations.


For the content of this tutorial, you **need to turn on the PSRAM function** of the Arduino IDE to ensure that the camera works properly.

![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/94.png)

## Camera Library Overview [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#camera-library-overview "Direct link to Camera Library Overview")

Before we start, we recommend you to read this chapter to understand the common camera functions. So that you can use these functions to complete your own project development or be able to read the program more easily.

### Part I: esp\_camera.h [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#part-i-esp_camerah "Direct link to Part I: esp_camera.h")

1. Configuration structure for camera initialization.

The following is an example of the configuration, just fill in according to the actual pin situation.

```cpp
static camera_config_t camera_example_config = {
        .pin_pwdn       = PWDN_GPIO_NUM,
        .pin_reset      = RESET_GPIO_NUM,
        .pin_xclk       = XCLK_GPIO_NUM,
        .pin_sccb_sda   = SIOD_GPIO_NUM,
        .pin_sccb_scl   = SIOC_GPIO_NUM,
        .pin_d7         = Y9_GPIO_NUM,
        .pin_d6         = Y8_GPIO_NUM,
        .pin_d5         = Y7_GPIO_NUM,
        .pin_d4         = Y6_GPIO_NUM,
        .pin_d3         = Y5_GPIO_NUM,
        .pin_d2         = Y4_GPIO_NUM,
        .pin_d1         = Y3_GPIO_NUM,
        .pin_d0         = Y2_GPIO_NUM,
        .pin_vsync      = VSYNC_GPIO_NUM,
        .pin_href       = HREF_GPIO_NUM,
        .pin_pclk       = PCLK_GPIO_NUM,

        .xclk_freq_hz   = 20000000, // The clock frequency of the image sensor
        .fb_location = CAMERA_FB_IN_PSRAM; // Set the frame buffer storage location
        .pixel_format   = PIXFORMAT_JPEG, // The pixel format of the image: PIXFORMAT_ + YUV422|GRAYSCALE|RGB565|JPEG
        .frame_size     = FRAMESIZE_UXGA, // The resolution size of the image: FRAMESIZE_ + QVGA|CIF|VGA|SVGA|XGA|SXGA|UXGA
        .jpeg_quality   = 12, // The quality of the JPEG image, ranging from 0 to 63.
        .fb_count       = 2, // The number of frame buffers to use.
        .grab_mode      = CAMERA_GRAB_WHEN_EMPTY //  The image capture mode.
    };
```

2. Initialize the camera driver.

After configuring `camera_example_config` in the above format, we need to use this function to initialize the camera driver.

```cpp
esp_err_t esp_camera_init(const camera_config_t* config);
```

- **Input Parameters**: Camera configuration parameters

- **Output**: ESP\_OK on success


note

Currently this function can only be called once and there is no way to de-initialize this module.

3. Obtain pointer to a frame buffer.

```cpp
camera_fb_t* esp_camera_fb_get();
```

Data structure of camera frame buffer:

```cpp
typedef struct {
    uint8_t * buf;              /*!< Pointer to the pixel data */
    size_t len;                 /*!< Length of the buffer in bytes */
    size_t width;               /*!< Width of the buffer in pixels */
    size_t height;              /*!< Height of the buffer in pixels */
    pixformat_t format;         /*!< Format of the pixel data */
    struct timeval timestamp;   /*!< Timestamp since boot of the first DMA buffer of the frame */
} camera_fb_t;
```

4. Return the frame buffer to be reused again.

```cpp
void esp_camera_fb_return(camera_fb_t * fb);
```

- **Input Parameters**: Pointer to the frame buffer

5. Get a pointer to the image sensor control structure.

```cpp
sensor_t * esp_camera_sensor_get();
```

- **Output**: pointer to the sensor

6. Save camera settings to non-volatile-storage (NVS).

```cpp
esp_err_t esp_camera_save_to_nvs(const char *key);
```

- **Input Parameters**: A unique nvs key name for the camera settings

7. Load camera settings from non-volatile-storage (NVS).

```cpp
esp_err_t esp_camera_load_from_nvs(const char *key);
```

- **Input Parameters**: A unique nvs key name for the camera settings

### Part II: img\_converters.h [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#part-ii-img_convertersh "Direct link to Part II: img_converters.h")

1. Convert image buffer to JPEG.

```cpp
bool fmt2jpg_cb(uint8_t *src, size_t src_len, uint16_t width, uint16_t height, pixformat_t format, uint8_t quality, jpg_out_cb cb, void * arg);
```

- **Input Parameters**:
  - **src**: Source buffer in RGB565, RGB888, YUYV or GRAYSCALE format
  - **src\_len**: Length in bytes of the source buffer
  - **width**: Width in pixels of the source image
  - **height**: Height in pixels of the source image
  - **format**: Format of the source image
  - **quality**: JPEG quality of the resulting image
  - **cp**: Callback to be called to write the bytes of the output JPEG
  - **arg**: Pointer to be passed to the callback
- **Output**: true on success


2. Convert camera frame buffer to JPEG.

```cpp
bool frame2jpg_cb(camera_fb_t * fb, uint8_t quality, jpg_out_cb cb, void * arg);
```

- **Input Parameters**:
  - **fb**: Source camera frame buffer
  - **quality**: JPEG quality of the resulting image
  - **cp**: Callback to be called to write the bytes of the output JPEG
  - **arg**: Pointer to be passed to the callback
- **Output**: true on success


3. Convert image buffer to JPEG buffer.

```cpp
bool fmt2jpg(uint8_t *src, size_t src_len, uint16_t width, uint16_t height, pixformat_t format, uint8_t quality, uint8_t ** out, size_t * out_len);
```

- **Input Parameters**:
  - **src**: Source buffer in RGB565, RGB888, YUYV or GRAYSCALE format
  - **src\_len**: Length in bytes of the source buffer
  - **width**: Width in pixels of the source image
  - **height**: Height in pixels of the source image
  - **format**: Format of the source image
  - **quality**: JPEG quality of the resulting image
  - **out**: Pointer to be populated with the address of the resulting buffer. You MUST free the pointer once you are done with it.
  - **out\_len**: Pointer to be populated with the length of the output buffer
- **Output**: true on success


4. Convert camera frame buffer to JPEG buffer.

```cpp
bool frame2jpg(camera_fb_t * fb, uint8_t quality, uint8_t ** out, size_t * out_len);
```

- **Input Parameters**:
  - **fb**: Source camera frame buffer
  - **quality**: JPEG quality of the resulting image
  - **out**: Pointer to be populated with the address of the resulting buffer
  - **out\_len**: Pointer to be populated with the length of the output buffer
- **Output**: true on success


5. Convert image buffer to BMP buffer.

```cpp
bool fmt2bmp(uint8_t *src, size_t src_len, uint16_t width, uint16_t height, pixformat_t format, uint8_t ** out, size_t * out_len);
```

- **Input Parameters**:
  - **src**: Source buffer in RGB565, RGB888, YUYV or GRAYSCALE format
  - **src\_len**: Length in bytes of the source buffer
  - **width**: Width in pixels of the source image
  - **height**: Height in pixels of the source image
  - **format**: Format of the source image
  - **quality**: JPEG quality of the resulting image
  - **out**: Pointer to be populated with the address of the resulting buffer.
  - **out\_len**: Pointer to be populated with the length of the output buffer
- **Output**: true on success


6. Convert camera frame buffer to BMP buffer.

```cpp
bool frame2bmp(camera_fb_t * fb, uint8_t ** out, size_t * out_len);
```

- **Input Parameters**:
  - **fb**: Source camera frame buffer
  - **quality**: JPEG quality of the resulting image
  - **cp**: Callback to be called to write the bytes of the output JPEG
  - **arg**: Pointer to be passed to the callback
- **Output**: true on success


### Part III: app\_httpd.cpp [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#part-iii-app_httpdcpp "Direct link to Part III: app_httpd.cpp")

note

This part of the library introduction is based on the Create a video preservation terminal -- Based WebServer section. This library is mainly used to perform image acquisition and face recognition functions for the web server. It is not directly included in the onboard package of ESP.

1. Face recognition function.

```cpp
static int run_face_recognition(fb_data_t *fb, std::list<dl::detect::result_t> *results)
```

- **Input Parameters**:

  - **fb**: a pointer to a struct representing a frame buffer containing image data.
  - **results**: a pointer to a list of detected face results.

2. Handles HTTP requests for BMP image files.

```cpp
static esp_err_t bmp_handler(httpd_req_t *req)
```

- **Input Parameters**: a pointer to a struct representing the HTTP request.

3. Encodes JPEG image data in a streaming fashion.

```cpp
static size_t jpg_encode_stream(void *arg, size_t index, const void *data, size_t len)
```

- **Input Parameters**:

  - **arg**: a pointer to a user-defined argument that is passed to the function.
  - **index**: an index value indicating the current position within the image data.
  - **data**: a pointer to a buffer containing the image data to be encoded.
  - **len**: the length of the data buffer.

4. Handles HTTP requests for capturing and streaming images from camera.

```cpp
static esp_err_t capture_handler(httpd_req_t *req)
```

- **Input Parameters**: a pointer to a struct representing the HTTP request.

5. Handles HTTP requests for streaming video from a camera.

```cpp
static esp_err_t stream_handler(httpd_req_t *req)
```

- **Input Parameters**: a pointer to a struct representing the HTTP request.

6. Initializes and starts a camera server that captures and streams video over HTTP.

```cpp
void startCameraServer()
```

## Taking photos with the camera [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#taking-photos-with-the-camera "Direct link to Taking photos with the camera")

Next we start with the most basic usage of the camera, for example, we will first use the camera to complete the image acquisition. The first project we will use the microSD card, the main task of this program is to get the camera footage every minute and then save the footage to the microSD card.

Before you start, do what I did and install the microSD card and the camera.

![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/91.jpg)

You can find the complete program code and the required dependency files below this link.

[**Download the Code**](https://github.com/limengdu/SeeedStudio-XIAO-ESP32S3-Sense-camera/tree/main/take_photos)

Here is the Arduino program for this project.

```cpp
#include "esp_camera.h"
#include "FS.h"
#include "SD.h"
#include "SPI.h"

#define CAMERA_MODEL_XIAO_ESP32S3 // Has PSRAM

#include "camera_pins.h"

unsigned long lastCaptureTime = 0; // Last shooting time
int imageCount = 1;                // File Counter
bool camera_sign = false;          // Check camera status
bool sd_sign = false;              // Check sd status

// Save pictures to SD card
void photo_save(const char * fileName) {
  // Take a photo
  camera_fb_t *fb = esp_camera_fb_get();
  if (!fb) {
    Serial.println("Failed to get camera frame buffer");
    return;
  }
  // Save photo to file
  writeFile(SD, fileName, fb->buf, fb->len);

  // Release image buffer
  esp_camera_fb_return(fb);

  Serial.println("Photo saved to file");
}

// SD card write file
void writeFile(fs::FS &fs, const char * path, uint8_t * data, size_t len){
    Serial.printf("Writing file: %s\n", path);

    File file = fs.open(path, FILE_WRITE);
    if(!file){
        Serial.println("Failed to open file for writing");
        return;
    }
    if(file.write(data, len) == len){
        Serial.println("File written");
    } else {
        Serial.println("Write failed");
    }
    file.close();
}

void setup() {
  Serial.begin(115200);
  while(!Serial); // When the serial monitor is turned on, the program starts to execute

  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sscb_sda = SIOD_GPIO_NUM;
  config.pin_sscb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.frame_size = FRAMESIZE_UXGA;
  config.pixel_format = PIXFORMAT_JPEG; // for streaming
  config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
  config.fb_location = CAMERA_FB_IN_PSRAM;
  config.jpeg_quality = 12;
  config.fb_count = 1;

  // if PSRAM IC present, init with UXGA resolution and higher JPEG quality
  //                      for larger pre-allocated frame buffer.
  if(config.pixel_format == PIXFORMAT_JPEG){
    if(psramFound()){
      config.jpeg_quality = 10;
      config.fb_count = 2;
      config.grab_mode = CAMERA_GRAB_LATEST;
    } else {
      // Limit the frame size when PSRAM is not available
      config.frame_size = FRAMESIZE_SVGA;
      config.fb_location = CAMERA_FB_IN_DRAM;
    }
  } else {
    // Best option for face detection/recognition
    config.frame_size = FRAMESIZE_240X240;
#if CONFIG_IDF_TARGET_ESP32S3
    config.fb_count = 2;
#endif
  }

  // camera init
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed with error 0x%x", err);
    return;
  }

  camera_sign = true; // Camera initialization check passes

  // Initialize SD card
  if(!SD.begin(21)){
    Serial.println("Card Mount Failed");
    return;
  }
  uint8_t cardType = SD.cardType();

  // Determine if the type of SD card is available
  if(cardType == CARD_NONE){
    Serial.println("No SD card attached");
    return;
  }

  Serial.print("SD Card Type: ");
  if(cardType == CARD_MMC){
    Serial.println("MMC");
  } else if(cardType == CARD_SD){
    Serial.println("SDSC");
  } else if(cardType == CARD_SDHC){
    Serial.println("SDHC");
  } else {
    Serial.println("UNKNOWN");
  }

  sd_sign = true; // sd initialization check passes

  Serial.println("Photos will begin in one minute, please be ready.");
}

void loop() {
  // Camera & SD available, start taking pictures
  if(camera_sign && sd_sign){
    // Get the current time
    unsigned long now = millis();

    //If it has been more than 1 minute since the last shot, take a picture and save it to the SD card
    if ((now - lastCaptureTime) >= 60000) {
      char filename[32];
      sprintf(filename, "/image%d.jpg", imageCount);
      photo_save(filename);
      Serial.printf("Saved picture：%s\n", filename);
      Serial.println("Photos will begin in one minute, please be ready.");
      imageCount++;
      lastCaptureTime = now;
    }
  }
}
```

note

The compilation and upload of this program requires two other dependencies, please go to GitHub and download them in full.

Please upload the program for XIAO ESP32S3, after the program is uploaded successfully, please turn on the serial monitor, adjust the camera to face the object you want to shoot, wait for one minute, the shot will be saved to the SD card. Next, XIAO will take a photo every minute.

![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/89.png)

Remove the microSD card and with the help of the card reader, you can see the photos saved inside the card.

### Program annotation [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#program-annotation "Direct link to Program annotation")

The program starts with the camera and SD card libraries we need to use, and the import of some pin dependency files we defined for the XIAO ESP32S3.

Then for easy reading, we define two functions one after another, one is the function `photo_save()` that saves the captured image to the SD card, and the other is the function `writeFile()` that writes the file.

```cpp
// Save pictures to SD card
void photo_save(const char * fileName) {
  // Take a photo
  camera_fb_t *fb = esp_camera_fb_get();
  if (!fb) {
    Serial.println("Failed to get camera frame buffer");
    return;
  }
  // Save photo to file
  writeFile(SD, fileName, fb->buf, fb->len);

  // Release image buffer
  esp_camera_fb_return(fb);

  Serial.println("Photo saved to file");
}
```

In the function that saves the image to the microSD card, two main tasks are accomplished. The first one is the acquisition of the picture and the second one is the call to the function that writes the file.

Getting the image can be done with `esp_camera_fb_get()`, the image information will be saved in the pointer `fb`, and then we can write the `buf` of `fb` to the SD card.

In the `Setup()` function, a large segment of the program is configuring the camera pins and camera initialization, we can just apply it directly by default. If you have requirements for the camera's pixels or quality, you can adjust the values inside according to the functions described in the [Camera Library Overview](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#camera-library-overview) chapter.

The last thing to do in the `loop()` function is to control the photos to be taken every minute and follow the incremental number as the file name suffix of the taken photos.

```cpp
if(camera_sign && sd_sign){
    // Get the current time
    unsigned long now = millis();

    //If it has been more than 1 minute since the last shot, take a picture and save it to the SD card
    if ((now - lastCaptureTime) >= 60000) {
      char filename[32];
      sprintf(filename, "/image%d.jpg", imageCount);
      photo_save(filename);
      Serial.printf("Saved picture：%s\n", filename);
      Serial.println("Photos will begin in one minute, please be ready.");
      imageCount++;
      lastCaptureTime = now;
    }
  }
```

Before executing the `loop()`, we configure two flag checks `camera_sign` and `sd_sign`. This ensures that the task of taking and saving pictures must be run after the camera and SD card checks have been successfully executed in `Setup()`.

## Project I: Making a handheld camera [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#project-i-making-a-handheld-camera "Direct link to Project I: Making a handheld camera")

Next, we use the above theoretical knowledge to create a super small photo artifact. The end result of this project is that the live camera feed is displayed on the Seeed Studio Round Display for XIAO, and when you lock the object you want to photograph, touch the screen and take a picture to record on the microSD card.

### Preliminary Preparation [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#preliminary-preparation "Direct link to Preliminary Preparation")

Before starting this project, you will need to prepare the following hardware in advance.

| Seeed Studio XIAO ESP32S3 Sense | Seeed Studio Round Display for XIAO |
| --- | --- |
| ![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/xiaoesp32s3sense.jpg) | ![](https://files.seeedstudio.com/wiki/round_display_for_xiao/rounddisplay.jpg) |
| [**Get One Now 🖱️**](https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html) | [**Get One Now 🖱️**](https://www.seeedstudio.com/Seeed-Studio-Round-Display-for-XIAO-p-5638.html) |

Since this project will use Round Display for XIAO, please read the contents of the **[Wiki environment configuration of the display expansion board](https://wiki.seeedstudio.com/get_start_round_display#software-preparation)**, install the necessary libraries and configure the TFT environment before you run the routines of this project.

Since the XIAO EPS32S3 Sense is designed with three pull-up resistors R4~R6 connected to the SD card slot, and the round display also has pull-up resistors, the SD card cannot be read when both are used at the same time. To solve this problem, we need to cut off J3 on the XIAO ESP32S3 Sense expansion board.

tip

However, **we need to thank engineer Mjrovai for the new method of using the microSD card slot on the XIAO ESP32S3 Sense at the same time**, which is also possible at software level. We can refer to **[his methods and procedures](https://github.com/Mjrovai/XIAO-ESP32S3-Sense/tree/main/camera_round_display_save_jpeg)**.

![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/33.png)

After disconnecting J3, the SD card slot on XIAO ESP32S3 Sense will not work properly, so you need to insert a microSD card into the SD card slot on the Round Display.

Next, please install the microSD card, XIAO ESP32S3 Sense and Round Display in order.

![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/101.gif)

tip

We recommend that you remove the camera module first to avoid scratching the camera when you cut the J3 connection with the blade.

### Specific operation [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#specific-operation "Direct link to Specific operation")

You can find the complete program code and the required dependency files below this link.

[**Download the Code**](https://github.com/limengdu/SeeedStudio-XIAO-ESP32S3-Sense-camera/tree/main/round_display_take_picture)

Here is the Arduino program for this project.

```c
#include <Arduino.h>
#include <TFT_eSPI.h>
#include <SPI.h>
#include "esp_camera.h"
#include "FS.h"
#include "SD.h"
#include "SPI.h"

#define CAMERA_MODEL_XIAO_ESP32S3 // Has PSRAM
#define TOUCH_INT D7

#include "camera_pins.h"

// Width and height of round display
const int camera_width = 240;
const int camera_height = 240;

// File Counter
int imageCount = 1;
bool camera_sign = false;          // Check camera status
bool sd_sign = false;              // Check sd status

TFT_eSPI tft = TFT_eSPI();

// SD card write file
void writeFile(fs::FS &fs, const char * path, uint8_t * data, size_t len){
    Serial.printf("Writing file: %s\n", path);

    File file = fs.open(path, FILE_WRITE);
    if(!file){
        Serial.println("Failed to open file for writing");
        return;
    }
    if(file.write(data, len) == len){
        Serial.println("File written");
    } else {
        Serial.println("Write failed");
    }
    file.close();
}

bool display_is_pressed(void)
{
    if(digitalRead(TOUCH_INT) != LOW) {
        delay(3);
        if(digitalRead(TOUCH_INT) != LOW)
        return false;
    }
    return true;
}

void setup() {
  // put your setup code here, to run once:
  Serial.begin(115200);
//  while(!Serial);

  // Camera pinout
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sscb_sda = SIOD_GPIO_NUM;
  config.pin_sscb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
//  config.frame_size = FRAMESIZE_UXGA;
  config.frame_size = FRAMESIZE_240X240;
//  config.pixel_format = PIXFORMAT_JPEG; // for streaming
  config.pixel_format = PIXFORMAT_RGB565;
  config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
  config.fb_location = CAMERA_FB_IN_PSRAM;
  config.jpeg_quality = 12;
  config.fb_count = 1;

  // if PSRAM IC present, init with UXGA resolution and higher JPEG quality
  //                      for larger pre-allocated frame buffer.
  if(config.pixel_format == PIXFORMAT_JPEG){
    if(psramFound()){
      config.jpeg_quality = 10;
      config.fb_count = 2;
      config.grab_mode = CAMERA_GRAB_LATEST;
    } else {
      // Limit the frame size when PSRAM is not available
      config.frame_size = FRAMESIZE_SVGA;
      config.fb_location = CAMERA_FB_IN_DRAM;
    }
  } else {
    // Best option for face detection/recognition
    config.frame_size = FRAMESIZE_240X240;
#if CONFIG_IDF_TARGET_ESP32S3
    config.fb_count = 2;
#endif
  }

  // camera init
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed with error 0x%x", err);
    return;
  }
  Serial.println("Camera ready");
  camera_sign = true; // Camera initialization check passes

  // Display initialization
  tft.init();
  tft.setRotation(1);
  tft.fillScreen(TFT_WHITE);

  // Initialize SD card
  if(!SD.begin(D2)){
    Serial.println("Card Mount Failed");
    return;
  }
  uint8_t cardType = SD.cardType();

  // Determine if the type of SD card is available
  if(cardType == CARD_NONE){
    Serial.println("No SD card attached");
    return;
  }

  Serial.print("SD Card Type: ");
  if(cardType == CARD_MMC){
    Serial.println("MMC");
  } else if(cardType == CARD_SD){
    Serial.println("SDSC");
  } else if(cardType == CARD_SDHC){
    Serial.println("SDHC");
  } else {
    Serial.println("UNKNOWN");
  }

  sd_sign = true; // sd initialization check passes

}

void loop() {
  if( sd_sign && camera_sign){

    // Take a photo
    camera_fb_t *fb = esp_camera_fb_get();
    if (!fb) {
      Serial.println("Failed to get camera frame buffer");
      return;
    }

    if(display_is_pressed()){
      Serial.println("display is touched");
      char filename[32];
      sprintf(filename, "/image%d.jpg", imageCount);
      // Save photo to file
      writeFile(SD, filename, fb->buf, fb->len);
      Serial.printf("Saved picture：%s\n", filename);
      imageCount++;
    }

    // Decode JPEG images
    uint8_t* buf = fb->buf;
    uint32_t len = fb->len;
    tft.startWrite();
    tft.setAddrWindow(0, 0, camera_width, camera_height);
    tft.pushColors(buf, len);
    tft.endWrite();

    // Release image buffer
    esp_camera_fb_return(fb);

    delay(10);
  }
}
```

Upload the program to XIAO ESP32S3 Sense, if the screen does not light up after successful upload, you may need to click the Reset button on XIAO, then you will see the monitoring screen displayed on the Round Display in real time. Click anywhere on the screen, the image will be recorded and saved in the microSD card.

![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/95.gif)

### Program annotation [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#program-annotation-1 "Direct link to Program annotation")

The configuration of the camera and the microSD card are the previous contents, so we will not repeat them here. For the use of microSD card, you can refer to the [XIAO ESP32S3 Sense file system](https://wiki.seeedstudio.com/xiao_esp32s3_sense_filesystem) Wiki to learn how to use it.

```cpp
// Take a photo
camera_fb_t *fb = esp_camera_fb_get();
if (!fb) {
  Serial.println("Failed to get camera frame buffer");
  return;
}

...

// Release image buffer
esp_camera_fb_return(fb);

delay(10);
```

The above program, which is the basic block of code for calling the camera, is divided into three parts: screen capture, exception exit, and releasing the photo buffer.

```cpp
if(display_is_pressed()){
  Serial.println("display is touched");
  char filename[32];
  sprintf(filename, "/image%d.jpg", imageCount);
  // Save photo to file
  writeFile(SD, filename, fb->buf, fb->len);
  Serial.printf("Saved picture：%s\n", filename);
  imageCount++;
}
```

The above program is used to checks if the screen is touched. If it is, the code saves the captured image to a file on an microSD card.

```cpp
// Decode JPEG images
uint8_t* buf = fb->buf;
uint32_t len = fb->len;
tft.startWrite();
tft.setAddrWindow(0, 0, camera_width, camera_height);
tft.pushColors(buf, len);
tft.endWrite();
```

This part of the code displays the captured image on a screen. It first retrieves the image buffer and its length from the `camera_fb_t` structure. Then, it sets up the screen to receive the image data and displays the image on the screen using the `pushColors()` function.

## Record short videos and save to microSD card [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#record-short-videos-and-save-to-microsd-card "Direct link to Record short videos and save to microSD card")

note

We do not recommend video encoding export on top of MCU because the current supported encoding library resources are too small and the operation is very complicated and tedious.

This example does not involve video encoding, and the exported video is an MJPG composite of AVI per frame, so the video recording may not be particularly good and satisfying. The purpose of this tutorial is to provide you with simple methods and ideas for recording short videos, and we welcome partners who have better solutions to submit PR to us.

In the previous chapters, we mastered how to use the camera to capture images. We know that a single image is stitched together to make a moving video picture. Based on this theory, our project in this chapter will guide you how to write a program to record a 10-second video every 1 minute and save it in a microSD card.

You can find the complete program code and the required dependency files below this link.

[**Download the Code**](https://github.com/limengdu/SeeedStudio-XIAO-ESP32S3-Sense-camera/tree/main/record_video)

Here is the Arduino program for this project.

```cpp
#include "esp_camera.h"
#include "FS.h"
#include "SD.h"
#include "SPI.h"
#include "esp_timer.h"

#define CAMERA_MODEL_XIAO_ESP32S3 // Has PSRAM

#include "camera_pins.h"

const int SD_PIN_CS = 21;

File videoFile;
bool camera_sign = false;
bool sd_sign = false;
unsigned long lastCaptureTime = 0;
unsigned long captureDuration = 10000; // 10 seconds
int imageCount = 0;

void setup() {
  Serial.begin(115200);
  while(!Serial);

  // Initialize the camera
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sscb_sda = SIOD_GPIO_NUM;
  config.pin_sscb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;
  config.frame_size = FRAMESIZE_SVGA;
  config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
  config.fb_location = CAMERA_FB_IN_PSRAM;
  config.jpeg_quality = 12;
  config.fb_count = 1;

  // camera init
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed with error 0x%x", err);
    return;
  }

  camera_sign = true;

  // Initialize the SD card
  if (!SD.begin(SD_PIN_CS)) {
    Serial.println("SD card initialization failed!");
    return;
  }

  uint8_t cardType = SD.cardType();

  // Determine if the type of SD card is available
  if(cardType == CARD_NONE){
    Serial.println("No SD card attached");
    return;
  }

  Serial.print("SD Card Type: ");
  if(cardType == CARD_MMC){
    Serial.println("MMC");
  } else if(cardType == CARD_SD){
    Serial.println("SDSC");
  } else if(cardType == CARD_SDHC){
    Serial.println("SDHC");
  } else {
    Serial.println("UNKNOWN");
  }

  sd_sign = true;

  Serial.println("Video will begin in one minute, please be ready.");
}

void loop() {
  // Camera & SD available, start taking video
  if (camera_sign && sd_sign) {
    // Get the current time
    unsigned long now = millis();

    //If it has been more than 1 minute since the last video capture, start capturing a new video
    if ((now - lastCaptureTime) >= 60000) {
      char filename[32];
      sprintf(filename, "/video%d.avi", imageCount);
      videoFile = SD.open(filename, FILE_WRITE);
      if (!videoFile) {
        Serial.println("Error opening video file!");
        return;
      }
      Serial.printf("Recording video：%s\n", filename);
      lastCaptureTime = now;

      // Start capturing video frames
      while ((millis() - lastCaptureTime) < captureDuration) {
        camera_fb_t *fb = esp_camera_fb_get();
        if (!fb) {
          Serial.println("Error getting framebuffer!");
          break;
        }
        videoFile.write(fb->buf, fb->len);
        esp_camera_fb_return(fb);
      }

      // Close the video file
      videoFile.close();
      Serial.printf("Video saved: %s\n", filename);
      imageCount++;

      Serial.println("Video will begin in one minute, please be ready.");

      // Wait for the remaining time of the minute
      delay(60000 - (millis() - lastCaptureTime));
    }
  }
}
```

Upload the code to XIAO ESP32S3 Sense, turn on the serial monitor, at this time please adjust the camera position to the object you want to record, after one minute, the orange LED on XIAO will start flashing and the recording will start and save to the microSD card.

![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/96.png)

note

Since the program does not involve settings such as encoding and frame rate, the video may open for only one second if there is no change in each frame of the recorded footage.

### Program annotation [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#program-annotation-2 "Direct link to Program annotation")

The core and key in the procedure of recording video is to keep acquiring the photo stream for a continuous period of 10 seconds and write it to the microSD card continuously.

```cpp
// Start capturing video frames
while ((millis() - lastCaptureTime) < captureDuration) {
  camera_fb_t *fb = esp_camera_fb_get();
  if (!fb) {
    Serial.println("Error getting framebuffer!");
    break;
  }
  videoFile.write(fb->buf, fb->len);
  esp_camera_fb_return(fb);
}
```

On top of that, we nest a layer of 1-minute wait judgments on the outside to ensure that the video starts every 1 minute.

```cpp
//If it has been more than 1 minute since the last video capture, start capturing a new video
if ((now - lastCaptureTime) >= 60000) {

  ...

  delay(60000 - (millis() - lastCaptureTime));
}
```

## Project II: Video Streaming [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#project-ii-video-streaming "Direct link to Project II: Video Streaming")

At the end of this tutorial, let's show a video streaming project. This project allows you to see a live video stream on a web page created by XIAO ESP32S3 Sense, and you can change the display of the screen by setting some parameters.

You can find the complete program code and the required dependency files below this link.

If you are using the esp32 boards package with **2.0.x** version on Arduino. Please download with:

[**Download the Code**](https://github.com/limengdu/SeeedStudio-XIAO-ESP32S3-Sense-camera/tree/main/CameraWebServer_for_esp-arduino_2.0.x)

If you are using the esp32 boards package with **3.0.x** version on Arduino. Please download with:

[**Download the Code**](https://github.com/limengdu/SeeedStudio-XIAO-ESP32S3-Sense-camera/tree/main/CameraWebServer_for_esp-arduino_3.0.x)

Here is the Arduino program for this project.

```cpp
#include "esp_camera.h"
#include <WiFi.h>

#define CAMERA_MODEL_XIAO_ESP32S3 // Has PSRAM

#include "camera_pins.h"

// ===========================
// Enter your WiFi credentials
// ===========================
const char* ssid = "**********";
const char* password = "**********";

void startCameraServer();
void setupLedFlash(int pin);

void setup() {
  Serial.begin(115200);
  while(!Serial);
  Serial.setDebugOutput(true);
  Serial.println();

  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sscb_sda = SIOD_GPIO_NUM;
  config.pin_sscb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.frame_size = FRAMESIZE_UXGA;
  config.pixel_format = PIXFORMAT_JPEG; // for streaming
  //config.pixel_format = PIXFORMAT_RGB565; // for face detection/recognition
  config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
  config.fb_location = CAMERA_FB_IN_PSRAM;
  config.jpeg_quality = 12;
  config.fb_count = 1;

  // if PSRAM IC present, init with UXGA resolution and higher JPEG quality
  //                      for larger pre-allocated frame buffer.
  if(config.pixel_format == PIXFORMAT_JPEG){
    if(psramFound()){
      config.jpeg_quality = 10;
      config.fb_count = 2;
      config.grab_mode = CAMERA_GRAB_LATEST;
    } else {
      // Limit the frame size when PSRAM is not available
      config.frame_size = FRAMESIZE_SVGA;
      config.fb_location = CAMERA_FB_IN_DRAM;
    }
  } else {
    // Best option for face detection/recognition
    config.frame_size = FRAMESIZE_240X240;
#if CONFIG_IDF_TARGET_ESP32S3
    config.fb_count = 2;
#endif
  }

  // camera init
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed with error 0x%x", err);
    return;
  }

  sensor_t * s = esp_camera_sensor_get();
  // initial sensors are flipped vertically and colors are a bit saturated
  if (s->id.PID == OV3660_PID) {
    s->set_vflip(s, 1); // flip it back
    s->set_brightness(s, 1); // up the brightness just a bit
    s->set_saturation(s, -2); // lower the saturation
  }
  // drop down frame size for higher initial frame rate
  if(config.pixel_format == PIXFORMAT_JPEG){
    s->set_framesize(s, FRAMESIZE_QVGA);
  }

// Setup LED FLash if LED pin is defined in camera_pins.h
#if defined(LED_GPIO_NUM)
  setupLedFlash(LED_GPIO_NUM);
#endif

  WiFi.begin(ssid, password);
  WiFi.setSleep(false);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("");
  Serial.println("WiFi connected");

  startCameraServer();

  Serial.print("Camera Ready! Use 'http://");
  Serial.print(WiFi.localIP());
  Serial.println("' to connect");
}

void loop() {
  // Do nothing. Everything is done in another task by the web server
  delay(10000);
}
```

Before uploading the program, you need to change the WiFi name and password in the code to your own. After uploading the program, if the XIAO ESP32C3 successfully connects to your WiFi, its IP address will be printed out.

caution

XIAO ESP32S3 If you perform this project for a long time, please pay attention to heat dissipation, XIAO will become very hot, please be careful of burns!

![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/97.png)

tip

As you can see in the above figure, if you turn on the output of debug information, then you may see some of the chip kernel's debug information printed out in the serial monitor. For example `[0;31mE (2947) MFN: Partition Not found[0m`, please don't worry about it, it doesn't affect the running of the program.\
\
Please open your browser, we recommend Edge or Google Chrome, and enter that IP address and you will see the configuration page for the video.\
\
note\
\
Please note that the device you are using the browser on needs to be on the same LAN as XIAO.\
\
After configuring the video stream specifications you want to set up, click **Start Stream** at the bottom of the left toolbar and you will see the live feed of the camera.\
\
![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/98.png)\
\
Fortunately, ESP32 has also officially added face recognition to the program. You can experience the feature by turning on the button switch for face recognition with reduced picture quality.\
\
tip\
\
For performance reasons, the quality of the screen cannot be higher than **CIF**, otherwise the web page will pop up with an error when you turn on the switch for face recognition.\
\
![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/99.png)\
\
Oh, my big face is circled.\
\
![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/100.png)\
\
## OV5640 AutoFocus [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#ov5640-autofocus "Direct link to OV5640 AutoFocus")\
\
### Hadware Preparation [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#hadware-preparation "Direct link to Hadware Preparation")\
\
| OV5640 Camera for XIAO ESP32S3 Sense |\
| --- |\
| ![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/OV5640.jpg) |\
| [**Get One Now 🖱️**](https://www.seeedstudio.com/OV5640-Camera-for-XIAO-ESP32S3-Sense-With-Heat-Sink-p-5739.html?qid=UXYOXT_08tfc9pt_1746512260418) |\
\
### Software Preparation [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#software-preparation "Direct link to Software Preparation")\
\
#### Method 1 [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#method-1 "Direct link to Method 1")\
\
Special thanks to **@Eric** for providing the open source code\
\
[**Download the Libraries**](https://github.com/0015/ESP32-OV5640-AF/tree/main)\
\
**Code Example**\
\
```cpp\
#include "esp_camera.h"\
#include <WiFi.h>\
#include "ESP32_OV5640_AF.h"\
\
#define CAMERA_MODEL_XIAO_ESP32S3 // Has PSRAM\
\
#include "camera_pins.h"\
\
const char* ssid = "";\
const char* password = "";\
\
void startCameraServer();\
void setupLedFlash(int pin);\
OV5640 ov5640 = OV5640();\
\
void setup() {\
  Serial.begin(115200);\
  while(!Serial);\
  Serial.setDebugOutput(true);\
  Serial.println();\
\
  camera_config_t config;\
  config.ledc_channel = LEDC_CHANNEL_0;\
  config.ledc_timer = LEDC_TIMER_0;\
  config.pin_d0 = Y2_GPIO_NUM;\
  config.pin_d1 = Y3_GPIO_NUM;\
  config.pin_d2 = Y4_GPIO_NUM;\
  config.pin_d3 = Y5_GPIO_NUM;\
  config.pin_d4 = Y6_GPIO_NUM;\
  config.pin_d5 = Y7_GPIO_NUM;\
  config.pin_d6 = Y8_GPIO_NUM;\
  config.pin_d7 = Y9_GPIO_NUM;\
  config.pin_xclk = XCLK_GPIO_NUM;\
  config.pin_pclk = PCLK_GPIO_NUM;\
  config.pin_vsync = VSYNC_GPIO_NUM;\
  config.pin_href = HREF_GPIO_NUM;\
  config.pin_sscb_sda = SIOD_GPIO_NUM;\
  config.pin_sscb_scl = SIOC_GPIO_NUM;\
  config.pin_pwdn = PWDN_GPIO_NUM;\
  config.pin_reset = RESET_GPIO_NUM;\
  config.xclk_freq_hz = 20000000;\
  config.frame_size = FRAMESIZE_UXGA;\
  config.pixel_format = PIXFORMAT_JPEG; // for streaming\
  //config.pixel_format = PIXFORMAT_RGB565; // for face detection/recognition\
  config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;\
  config.fb_location = CAMERA_FB_IN_PSRAM;\
  config.jpeg_quality = 12;\
  config.fb_count = 1;\
\
  // if PSRAM IC present, init with UXGA resolution and higher JPEG quality\
  //                      for larger pre-allocated frame buffer.\
  if(config.pixel_format == PIXFORMAT_JPEG){\
    if(psramFound()){\
      config.jpeg_quality = 10;\
      config.fb_count = 2;\
      config.grab_mode = CAMERA_GRAB_LATEST;\
    } else {\
      // Limit the frame size when PSRAM is not available\
      config.frame_size = FRAMESIZE_SVGA;\
      config.fb_location = CAMERA_FB_IN_DRAM;\
    }\
  } else {\
    // Best option for face detection/recognition\
    config.frame_size = FRAMESIZE_240X240;\
#if CONFIG_IDF_TARGET_ESP32S3\
    config.fb_count = 2;\
#endif\
  }\
\
  // camera init\
  esp_err_t err = esp_camera_init(&config);\
  if (err != ESP_OK) {\
    Serial.printf("Camera init failed with error 0x%x", err);\
    return;\
  }\
\
  sensor_t * s = esp_camera_sensor_get();\
  ov5640.start(s);\
\
    if (ov5640.focusInit() == 0) {\
    Serial.println("OV5640_Focus_Init Successful!");\
  }\
\
  if (ov5640.autoFocusMode() == 0) {\
    Serial.println("OV5640_Auto_Focus Successful!");\
  }\
\
// Setup LED FLash if LED pin is defined in camera_pins.h\
#if defined(LED_GPIO_NUM)\
  setupLedFlash(LED_GPIO_NUM);\
#endif\
\
  WiFi.begin(ssid, password);\
  WiFi.setSleep(false);\
\
  while (WiFi.status() != WL_CONNECTED) {\
    delay(500);\
    Serial.print(".");\
  }\
  Serial.println("");\
  Serial.println("WiFi connected");\
\
  startCameraServer();\
\
  Serial.print("Camera Ready! Use 'http://");\
  Serial.print(WiFi.localIP());\
  Serial.println("' to connect");\
}\
\
void loop() {\
  uint8_t rc = ov5640.getFWStatus();\
  Serial.printf("FW_STATUS = 0x%x\n", rc);\
\
  if (rc == -1) {\
    Serial.println("Check your OV5640");\
  } else if (rc == FW_STATUS_S_FOCUSED) {\
    Serial.println("Focused!");\
  } else if (rc == FW_STATUS_S_FOCUSING) {\
    Serial.println("Focusing!");\
  }\
}\
```\
\
### Results Chart [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#results-chart "Direct link to Results Chart")\
\
tip\
\
The resolution needs to be above 1280\*1024 to see the focusing effect, the screen will lag and you need to wait for the screen for a while when focusing.\
\
![](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/OV5640.gif)\
\
#### Method 2 [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#method-2 "Direct link to Method 2")\
\
tip\
\
The resolution needs to be above 1600\*1200 to see the focusing effect, the screen will lag and you need to wait for the screen for a while when focusing.\
\
Download the following zip file and add it to Arudino\
\
- **\[ZIP\]** [OV5640 Auto](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/img/OV5640_AF.zip)\
\
tip\
\
The OV5640 in the libraries of method 1 and method 2 cannot exist at the same time\
\
```cpp\
#include "esp_camera.h"\
#include <WiFi.h>\
#include "ESP32_OV5640_AF.h"\
\
#define CAMERA_MODEL_XIAO_ESP32S3 // Has PSRAM\
\
#include "camera_pins.h"\
\
const char *ssid = "";\
const char *password = "";\
\
void startCameraServer();\
void setupLedFlash(int pin);\
OV5640 ov5640 = OV5640();\
\
void setup() {\
  Serial.begin(115200);\
\
  camera_config_t config;\
  config.ledc_channel = LEDC_CHANNEL_0;\
  config.ledc_timer = LEDC_TIMER_0;\
  config.pin_d0 = Y2_GPIO_NUM;\
  config.pin_d1 = Y3_GPIO_NUM;\
  config.pin_d2 = Y4_GPIO_NUM;\
  config.pin_d3 = Y5_GPIO_NUM;\
  config.pin_d4 = Y6_GPIO_NUM;\
  config.pin_d5 = Y7_GPIO_NUM;\
  config.pin_d6 = Y8_GPIO_NUM;\
  config.pin_d7 = Y9_GPIO_NUM;\
  config.pin_xclk = XCLK_GPIO_NUM;\
  config.pin_pclk = PCLK_GPIO_NUM;\
  config.pin_vsync = VSYNC_GPIO_NUM;\
  config.pin_href = HREF_GPIO_NUM;\
  config.pin_sscb_sda = SIOD_GPIO_NUM;\
  config.pin_sscb_scl = SIOC_GPIO_NUM;\
  config.pin_pwdn = PWDN_GPIO_NUM;\
  config.pin_reset = RESET_GPIO_NUM;\
  config.xclk_freq_hz = 20000000;\
  config.frame_size = FRAMESIZE_UXGA;\
  config.pixel_format = PIXFORMAT_JPEG;\
  config.grab_mode = CAMERA_GRAB_LATEST;\
  config.fb_location = CAMERA_FB_IN_PSRAM;\
  config.jpeg_quality = 10;\
  config.fb_count = 2;\
\
  if(psramFound()){\
    config.jpeg_quality = 10;\
    config.fb_count = 2;\
    config.grab_mode = CAMERA_GRAB_LATEST;\
  } else {\
    // Limit the frame size when PSRAM is not available\
    config.frame_size = FRAMESIZE_SVGA;\
    config.fb_location = CAMERA_FB_IN_DRAM;\
  }\
\
  esp_err_t err = esp_camera_init(&config);\
  if (err != ESP_OK) {\
    Serial.printf("Camera init failed with error 0x%x", err);\
    return;\
  }\
\
  // auto focus\
#if 1\
  sensor_t* sensor = esp_camera_sensor_get();\
  int ret = 0;\
  ov5640.start(sensor);\
\
  if (ov5640.focusInit() == 0) {\
      Serial.println("OV5640_Focus_Init Successful!");\
  } else {\
      Serial.println("OV5640_Focus_Init Failed!");\
  }\
\
  ret = ov5640.autoFocusMode(false);\
  if (ret == 0) {\
    Serial.println("OV5640_Auto_Focus Successful!");\
  } else {\
    Serial.printf("OV5640_Auto_Focus Failed! - [%d]\n", ret);\
  }\
#endif\
\
  WiFi.begin(ssid, password);\
  WiFi.setSleep(false);\
\
  while (WiFi.status() != WL_CONNECTED) {\
    delay(500);\
    Serial.print(".");\
  }\
  Serial.println("\nWiFi connected");\
\
  startCameraServer();\
\
  Serial.printf("Camera Ready! Use 'http://%s' to connect\n", WiFi.localIP().toString().c_str());\
}\
\
void loop() {\
  if (Serial.available()) {\
    sensor_t* sensor = esp_camera_sensor_get();\
    int ret = 0;\
\
    switch (Serial.read()) {\
      case 'b':\
        ret = sensor->set_reg(sensor, 0x3022, 0xff, 0x03);\
        Serial.printf("begin to auto focus - %d\n", ret);\
        break;\
      case 's':\
        ret = sensor->set_reg(sensor, 0x3022, 0xff, 0x06);\
        Serial.printf("focus stop here - %d\n", ret);\
        break;\
    }\
  }\
\
  uint8_t rc = ov5640.getFWStatus();\
  Serial.printf("FW_STATUS = 0x%x\n", rc);\
\
  if (rc == -1) {\
    Serial.println("Check your OV5640");\
  } else if (rc == FW_STATUS_S_FOCUSED) {\
    Serial.println("Focused!");\
  } else if (rc == FW_STATUS_S_FOCUSING) {\
    Serial.println("Focusing!");\
  } else {\
  }\
\
  delay(1000);\
}\
```\
\
tip\
\
Mode 1 is recommended because it has a more pronounced focusing effect than Mode 2 and provides a sharper image.\
\
## Troubleshooting [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#troubleshooting "Direct link to Troubleshooting")\
\
### Q1: When XIAO ESP32S3 Sense and Round Display are used together, do I have to cut the J3 pin? Which SD card slot can be used? [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#q1-when-xiao-esp32s3-sense-and-round-display-are-used-together-do-i-have-to-cut-the-j3-pin-which-sd-card-slot-can-be-used "Direct link to Q1: When XIAO ESP32S3 Sense and Round Display are used together, do I have to cut the J3 pin? Which SD card slot can be used?")\
\
A: In principle, you need to cut the J3 pin when XIAO ESP32S3 Sense is used together with Round Display to use microSD card. The reason is that there are pull-up resistors in the design of the circuit of both expansion boards, so theoretically, if two pull-up resistors work at the same time, then the SD card slot will not work properly. An error message of SD card mount failure will appear. Since the pull-up resistor on the Round Display cannot be blocked, you need to cut J3 on the sense expansion board to make sure only one pull-up resistor is working when the two are used together. This also determines that when both are used together, there is and only the SD card slot on the Round Display is active.\
\
However, **we need to thank engineer Mjrovai for the new method of using the microSD card slot on the XIAO ESP32S3 Sense at the same time**, which is also possible at software level. We can refer to **[his methods and procedures](https://github.com/Mjrovai/XIAO-ESP32S3-Sense/tree/main/camera_round_display_save_jpeg)**.\
\
## Tech Support & Product Discussion [​](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/\#tech-support--product-discussion "Direct link to Tech Support & Product Discussion")\
\
Thank you for choosing our products! We are here to provide you with different support to ensure that your experience with our products is as smooth as possible. We offer several communication channels to cater to different preferences and needs.\
\
giscus\
\
#### [0 reactions](https://github.com/Seeed-Studio/wiki-documents/discussions/548)\
\
#### [15 comments](https://github.com/Seeed-Studio/wiki-documents/discussions/548)\
\
#### ·\
\
#### 9 replies\
\
_– powered by [giscus](https://giscus.app/)_\
\
- Oldest\
- Newest\
\
[![@notevanrutten](https://avatars.githubusercontent.com/u/58713424?u=a46353c1676a83eeace2d56aa0b0f7cad3024988&v=4)notevanrutten](https://github.com/notevanrutten) [Aug 24, 2023](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-6816459)\
\
Will there be a guide released on how to utilize the auto-focus feature on the OV5640 module?\
\
2\
\
2 replies\
\
[![@xzxcessarr](https://avatars.githubusercontent.com/u/94599829?u=6ed075e70e44fd93164e0d15cf1aaa089cfeb4de&v=4)](https://github.com/xzxcessarr)\
\
[xzxcessarr](https://github.com/xzxcessarr) [Aug 25, 2023](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-6818721)\
\
Collaborator\
\
Hello, the flash bin of the module we provide include the auto-focus feature, so there is no more step for you to set.\
\
[![@xzxcessarr](https://avatars.githubusercontent.com/u/94599829?u=6ed075e70e44fd93164e0d15cf1aaa089cfeb4de&v=4)](https://github.com/xzxcessarr)\
\
[xzxcessarr](https://github.com/xzxcessarr) [Aug 25, 2023](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-6818775)\
\
Collaborator\
\
If you found any problem occur, please tell us, thanks for your feedback!\
\
[![@userpc42069](https://avatars.githubusercontent.com/u/144526768?v=4)userpc42069](https://github.com/userpc42069) [Sep 9, 2023](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-6954558)\
\
Is there a way I can use this board as a webcam or a wired camera by connecting it to my laptop?\
\
2\
\
0 replies\
\
[![@23Neo23](https://avatars.githubusercontent.com/u/107336835?v=4)23Neo23](https://github.com/23Neo23) [Sep 29, 2023](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-7139702)\
\
can i use the sense and the camera to webstream using circutpython\
\
1\
\
0 replies\
\
[![@haya-sann](https://avatars.githubusercontent.com/u/4127288?u=ee0a6a07a98534f104e9dcd07cdfffce3a82cdaf&v=4)haya-sann](https://github.com/haya-sann) [Sep 25, 2024](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-10752427)\
\
i tried [https://github.com/limengdu/SeeedStudio-XIAO-ESP32S3-Sense-camera/tree/main/CameraWebServer](https://github.com/limengdu/SeeedStudio-XIAO-ESP32S3-Sense-camera/tree/main/CameraWebServer) .\
\
However, the Arduino IDE gave the following compiler error.\
\
Do you have any advice on how to fix it?\
\
```\
/XIAO_ESP32S3/CameraWebServer/app_httpd.cpp: In function 'void setupLedFlash(int)':\
/XIAO_ESP32S3/CameraWebServer/app_httpd.cpp:1389:5: error: 'ledcSetup' was not declared in this scope; did you mean 'ledc_stop'?\
 1389 |     ledcSetup(LED_LEDC_CHANNEL, 5000, 8);\
      |     ^~~~~~~~~\
      |     ledc_stop\
/XIAO_ESP32S3/CameraWebServer/app_httpd.cpp:1390:5: error: 'ledcAttachPin' was not declared in this scope; did you mean 'ledcAttach'?\
 1390 |     ledcAttachPin(pin, LED_LEDC_CHANNEL);\
      |     ^~~~~~~~~~~~~\
      |     ledcAttach\
\
exit status 1\
\
Compilation error: 'ledcSetup' was not declared in this scope; did you mean 'ledc_stop'?\
```\
\
1\
\
1 reply\
\
[![@aDW-code](https://avatars.githubusercontent.com/u/81356222?v=4)](https://github.com/aDW-code)\
\
[aDW-code](https://github.com/aDW-code) [Sep 25, 2024](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-10756992)\
\
Hi, I researched the error message you provided and found a similar issue discussed in this [forum topic](https://forum.arduino.cc/t/ledcsetup-with-esp32-core-v3-0-0-not-work/1266221). It seems the issue stems from a change in the ESP32 core version, as the old API was removed. This [reference document](https://github.com/espressif/arduino-esp32/blob/master/docs/en/migration_guides/2.x_to_3.0.rst#ledc) provides more details on the changes. You might be able to resolve the error by updating your code according to the compiler's suggestions.\
\
👀1\
\
[![@gesGitHub](https://avatars.githubusercontent.com/u/6896301?v=4)gesGitHub](https://github.com/gesGitHub) [Oct 26, 2024](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-11063211)\
\
How do we tell which version of ESP32S3 Sense or the Camera module is in my possession? Version 2 or version 3?\
\
1\
\
1 reply\
\
[![@gesGitHub](https://avatars.githubusercontent.com/u/6896301?v=4)](https://github.com/gesGitHub)\
\
[gesGitHub](https://github.com/gesGitHub) [Oct 26, 2024](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-11063231)\
\
I have v1.0 of the camera module but how to tell which version of ESP32S3 Sense I have?\
\
[![@DharienDz](https://avatars.githubusercontent.com/u/191029580?v=4)DharienDz](https://github.com/DharienDz) [Dec 8, 2024](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-11499878)\
\
Hi, I have been trying so hard to make my own camerawebser program, but I have had complications with my code, the camera and the web server do not work and apparently a watchdog is activated in the program, displaying the same messages on the serial port.\
\
my code\
\
#include <WiFi.h>\
\
#include "esp\_camera.h"\
\
#include "esp\_http\_server.h"\
\
// Configuración de red WiFi\
\
const char\* ssid = "TuSSID";\
\
const char\* password = "TuPassword";\
\
// Pines de la cámara OV2640 (para Xiao ESP32S3)\
\
#define PWDN\_GPIO\_NUM -1\
\
#define RESET\_GPIO\_NUM -1\
\
#define XCLK\_GPIO\_NUM 0\
\
#define SIOD\_GPIO\_NUM 18\
\
#define SIOC\_GPIO\_NUM 17\
\
#define Y9\_GPIO\_NUM 36\
\
#define Y8\_GPIO\_NUM 37\
\
#define Y7\_GPIO\_NUM 38\
\
#define Y6\_GPIO\_NUM 39\
\
#define Y5\_GPIO\_NUM 40\
\
#define Y4\_GPIO\_NUM 41\
\
#define Y3\_GPIO\_NUM 42\
\
#define Y2\_GPIO\_NUM 21\
\
#define VSYNC\_GPIO\_NUM 5\
\
#define HREF\_GPIO\_NUM 4\
\
#define PCLK\_GPIO\_NUM 3\
\
// Declaración de funciones\
\
void startCameraServer();\
\
void setup() {\
\
Serial.begin(115200);\
\
Serial.println("Inicializando...");\
\
// Configuración de la cámara\
\
camera\_config\_t config;\
\
config.ledc\_channel = LEDC\_CHANNEL\_0;\
\
config.ledc\_timer = LEDC\_TIMER\_0;\
\
config.pin\_d0 = Y2\_GPIO\_NUM;\
\
config.pin\_d1 = Y3\_GPIO\_NUM;\
\
config.pin\_d2 = Y4\_GPIO\_NUM;\
\
config.pin\_d3 = Y5\_GPIO\_NUM;\
\
config.pin\_d4 = Y6\_GPIO\_NUM;\
\
config.pin\_d5 = Y7\_GPIO\_NUM;\
\
config.pin\_d6 = Y8\_GPIO\_NUM;\
\
config.pin\_d7 = Y9\_GPIO\_NUM;\
\
config.pin\_xclk = XCLK\_GPIO\_NUM;\
\
config.pin\_pclk = PCLK\_GPIO\_NUM;\
\
config.pin\_vsync = VSYNC\_GPIO\_NUM;\
\
config.pin\_href = HREF\_GPIO\_NUM;\
\
config.pin\_sccb\_sda = SIOD\_GPIO\_NUM;\
\
config.pin\_sccb\_scl = SIOC\_GPIO\_NUM;\
\
config.pin\_pwdn = PWDN\_GPIO\_NUM;\
\
config.pin\_reset = RESET\_GPIO\_NUM;\
\
config.xclk\_freq\_hz = 20000000;\
\
config.pixel\_format = PIXFORMAT\_JPEG;\
\
// Tamaño de imagen y calidad\
\
config.frame\_size = FRAMESIZE\_QVGA;\
\
config.jpeg\_quality = 10;\
\
config.fb\_count = 2;\
\
// Inicializar la cámara\
\
if (esp\_camera\_init(&config) != ESP\_OK) {\
\
Serial.println("Error al inicializar la cámara. Reiniciando...");\
\
ESP.restart();\
\
}\
\
Serial.println("Cámara inicializada correctamente.");\
\
// Conectar a la red WiFi\
\
WiFi.begin(ssid, password);\
\
Serial.println("Conectando a WiFi...");\
\
while (WiFi.status() != WL\_CONNECTED) {\
\
delay(500);\
\
Serial.print(".");\
\
}\
\
Serial.println("\\nConexión WiFi establecida.");\
\
Serial.print("Dirección IP: ");\
\
Serial.println(WiFi.localIP());\
\
// Iniciar el servidor de la cámara\
\
startCameraServer();\
\
}\
\
void loop() {\
\
delay(10000); // Mantener el sistema corriendo\
\
}\
\
// Configuración del servidor de cámara\
\
void startCameraServer() {\
\
httpd\_config\_t config = HTTPD\_DEFAULT\_CONFIG();\
\
config.server\_port = 80;\
\
httpd\_handle\_t server = NULL;\
\
if (httpd\_start(&server, &config) == ESP\_OK) {\
\
httpd\_uri\_t uri\_stream = {\
\
.uri = "/",\
\
.method = HTTP\_GET,\
\
.handler = \[\](httpd\_req\_t\* req) -> esp\_err\_t {\
\
camera\_fb\_t\* fb = esp\_camera\_fb\_get();\
\
if (!fb) {\
\
httpd\_resp\_send\_500(req);\
\
return ESP\_FAIL;\
\
}\
\
httpd\_resp\_set\_type(req, "image/jpeg");\
\
httpd\_resp\_send(req, (const char\*)fb->buf, fb->len);\
\
esp\_camera\_fb\_return(fb);\
\
return ESP\_OK;\
\
},\
\
.user\_ctx = NULL\
\
};\
\
httpd\_register\_uri\_handler(server, &uri\_stream);\
\
Serial.println("Servidor web iniciado correctamente.");\
\
Serial.printf("Accede a: http://%s/\\n", WiFi.localIP().toString().c\_str());\
\
} else {\
\
Serial.println("Error al iniciar el servidor web.");\
\
}\
\
}\
\
serial port\
\
ESP-ROM:esp32s3-20210327\
\
ESP-ROM:esp32s3-20210327\
\
Build:Mar 27 2021\
\
rst:0x8 (TG1WDT\_SYS\_RST),boot:0x8 (SPI\_FAST\_FLASH\_BOOT)\
\
Saved PC:0x40376c31\
\
SPIWP:0xee\
\
mode:DIO, clock div:1\
\
load:0x3fce3818,len:0x109c\
\
load:0x403c9700,len:0x4\
\
load:0x403c9704,len:0xb50\
\
load:0x403cc700,len:0x2fe4\
\
entry 0x403c98ac\
\
Inicializando...\
\
ESP-ROM:esp32s3-20210327\
\
Build:Mar 27 2021\
\
.......\
\
1\
\
0 replies\
\
[![@Mnadi121](https://avatars.githubusercontent.com/u/129031641?v=4)Mnadi121](https://github.com/Mnadi121) [Jan 17, 2025](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-11862288)\
\
That is Generic ONVIF and RTSP support for legacy camera connection?\
\
1\
\
0 replies\
\
[![@skittleson](https://avatars.githubusercontent.com/u/1360499?u=4411b27bf5b22237af032022b4d5413e4d165741&v=4)skittleson](https://github.com/skittleson) [Sep 23, 2025](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-14490816)\
\
For micropython with OV5640 cam, i had to flash it with the latest release from [https://github.com/cnadler86/micropython-camera-API](https://github.com/cnadler86/micropython-camera-API) in releases section for this module. Here is github gist of an example sending it to a ntfy notification [https://gist.github.com/skittleson/e869a039a01b66fb8add218053b663ef](https://gist.github.com/skittleson/e869a039a01b66fb8add218053b663ef)\
\
1\
\
0 replies\
\
[![@1Krosx1](https://avatars.githubusercontent.com/u/187992493?u=978ac5a0dea3e108091596beb97fc40e79134787&v=4)1Krosx1](https://github.com/1Krosx1) [Sep 28, 2025](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-14532751)\
\
Is SX esp32 s3 support other 0V5460?\
\
1\
\
0 replies\
\
[![@albinea](https://avatars.githubusercontent.com/u/164668106?v=4)albinea](https://github.com/albinea) [Oct 12, 2025](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-14657690)\
\
i have xiao esp32s3 sense with OV3660 sensor no matter what i do i cant get video streaming and capture image only the website is loading i cant get the image\
\
1\
\
1 reply\
\
[![@bleaaach](https://avatars.githubusercontent.com/u/90844472?u=962f5072dbe0a97f7e53f62aa9d40a5031646ee5&v=4)](https://github.com/bleaaach)\
\
[bleaaach](https://github.com/bleaaach) [Oct 13, 2025](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-14663509)\
\
Contributor\
\
Hi,\
\
Please provide the relevant logs, and confirm whether you have configured the PSRAM according to our wiki. Please do not skip any steps.\
\
Please flash a model on our SenseCraft AI platform to ensure that the camera functions properly on the hardware.\
\
[https://sensecraft.seeed.cc/ai/home](https://sensecraft.seeed.cc/ai/home)\
\
[![@1Krosx1](https://avatars.githubusercontent.com/u/187992493?u=978ac5a0dea3e108091596beb97fc40e79134787&v=4)1Krosx1](https://github.com/1Krosx1) [Oct 13, 2025](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-14661501)\
\
i have Xiao and the reason why i want OV5640 is that it keeps\
shattering green pigment in the original camera.\
\
[…](https://giscus.app/widget?origin=https%3A%2F%2Fwiki.seeedstudio.com%2Fxiao_esp32s3_camera_usage%2F%23comments&session=&repo=Seeed-Studio%2Fwiki-documents&repoId=MDEwOlJlcG9zaXRvcnkzMDM5NTk0Nzk%3D&category=Q%26A&categoryId=DIC_kwDOEh4Nt84CTIbM&term=Camera+Usage+for+Sense+Version+%7C+Seeed+Studio+Wiki&number=&strict=1&reactionsEnabled=1&emitMetadata=0&inputPosition=bottom&theme=dark_tritanopia&description=This+tutorial+will+explain+how+to+properly+use+the+camera+on+the+XIAO+ESP32S3+Sense.&backLink=https%3A%2F%2Fwiki.seeedstudio.com%2Fxiao_esp32s3_camera_usage%2F#)\
\
On Sun, 12 Oct 2025 at 17:34, ALBIN ANTONY \*\*\*@\*\*\*.\*\*\*> wrote:\
i have xiao esp32s3 sense with OV3660 sensor no matter what i do i cant\
get video streaming and capture image only the website is loading i cant\
get the image\
\
—\
Reply to this email directly, view it on GitHub\
< [#548 (comment)](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-14657690) >,\
or unsubscribe\
< [https://github.com/notifications/unsubscribe-auth/BM2ITLNKZDB6D6DGFDWESWT3XIOCTAVCNFSM6AAAAACHJ5DJ7WVHI2DSMVQWIX3LMV43URDJONRXK43TNFXW4Q3PNVWWK3TUHMYTINRVG43DSMA](https://github.com/notifications/unsubscribe-auth/BM2ITLNKZDB6D6DGFDWESWT3XIOCTAVCNFSM6AAAAACHJ5DJ7WVHI2DSMVQWIX3LMV43URDJONRXK43TNFXW4Q3PNVWWK3TUHMYTINRVG43DSMA) >\
.\
You are receiving this because you commented.Message ID:\
\*\*\*@\*\*\*.\*\*\*\
.com>\
\
1\
\
1 reply\
\
[![@bleaaach](https://avatars.githubusercontent.com/u/90844472?u=962f5072dbe0a97f7e53f62aa9d40a5031646ee5&v=4)](https://github.com/bleaaach)\
\
[bleaaach](https://github.com/bleaaach) [Oct 13, 2025](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-14664045)\
\
Contributor\
\
Hi, could you please provide relevant screenshots so that we can analyze the issue? Was the problem present as soon as you received the product? Additionally, do you also get the same green screen when testing on our SenseCraft AI platform?\
\
[https://sensecraft.seeed.cc/ai/home](https://sensecraft.seeed.cc/ai/home)\
\
[![@albinea](https://avatars.githubusercontent.com/u/164668106?v=4)albinea](https://github.com/albinea) [Oct 15, 2025](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-14689186)\
\
edited\
\
i used the product as soon as i got it i tested the camera module after a\
few days then i knew the thing was not working\
as screen shot what should i give u\
how to get the logs of this board i havent used sense craft ai i will try\
it and share what happens\
\
[…](https://giscus.app/widget?origin=https%3A%2F%2Fwiki.seeedstudio.com%2Fxiao_esp32s3_camera_usage%2F%23comments&session=&repo=Seeed-Studio%2Fwiki-documents&repoId=MDEwOlJlcG9zaXRvcnkzMDM5NTk0Nzk%3D&category=Q%26A&categoryId=DIC_kwDOEh4Nt84CTIbM&term=Camera+Usage+for+Sense+Version+%7C+Seeed+Studio+Wiki&number=&strict=1&reactionsEnabled=1&emitMetadata=0&inputPosition=bottom&theme=dark_tritanopia&description=This+tutorial+will+explain+how+to+properly+use+the+camera+on+the+XIAO+ESP32S3+Sense.&backLink=https%3A%2F%2Fwiki.seeedstudio.com%2Fxiao_esp32s3_camera_usage%2F#)\
\
On Mon, Oct 13, 2025 at 3:28 PM 008 \*\*\*@\*\*\*.\*\*\*> wrote:\
\
\> Hi, could you please provide relevant screenshots so that we can analyze\
\> the issue? Was the problem present as soon as you received the product?\
\> Additionally, do you also get the same green screen when testing on our\
\> SenseCraft AI platform?\
\> [https://sensecraft.seeed.cc/ai/home](https://sensecraft.seeed.cc/ai/home)\
>\
> —\
\> Reply to this email directly, view it on GitHub\
\> < [#548 (reply in thread)](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-14664045) >,\
\> or unsubscribe\
\> < [https://github.com/notifications/unsubscribe-auth/BHIKFSWMTY43SAMHKPOLCF33XNZVXAVCNFSM6AAAAACHJ5DJ7WVHI2DSMVQWIX3LMV43URDJONRXK43TNFXW4Q3PNVWWK3TUHMYTINRWGQYDINI](https://github.com/notifications/unsubscribe-auth/BHIKFSWMTY43SAMHKPOLCF33XNZVXAVCNFSM6AAAAACHJ5DJ7WVHI2DSMVQWIX3LMV43URDJONRXK43TNFXW4Q3PNVWWK3TUHMYTINRWGQYDINI) >\
> .\
\> You are receiving this because you commented.Message ID:\
\> <Seeed-Studio/wiki-documents/repo-discussions/548/comments/14664045@\
\> github.com>\
>\
\
1\
\
1 reply\
\
[![@albinea](https://avatars.githubusercontent.com/u/164668106?v=4)](https://github.com/albinea)\
\
[albinea](https://github.com/albinea) [Oct 19, 2025](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-14720889)\
\
i have an update when i change the pixel format to grayscale its working video streaming and capturing\
\
[![@davefes](https://avatars.githubusercontent.com/u/78183339?v=4)davefes](https://github.com/davefes) [Oct 17, 2025](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-14713778)\
\
In this tutorial you mention:\
\
esp\_err\_t esp\_camera\_save\_to\_nvs(const char \*key);\
\
esp\_err\_t esp\_camera\_load\_from\_nvs(const char \*key);\
\
but I do not see them anywhere in source code. Could you point me to\
\
the relevant information.\
\
Thank you.\
\
1\
\
1 reply\
\
[![@davefes](https://avatars.githubusercontent.com/u/78183339?v=4)](https://github.com/davefes)\
\
[davefes](https://github.com/davefes) [Oct 21, 2025](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-14736846)\
\
I have tried to use these functions and when I saw it mentioned in this tutorial I hoped to learn from your example. I meant I could not see those functions being used in your source code. I didn't see `Preferences.h` anywhere, so maybe you had used EEPROM to store some variables using those functions in the past.\
\
Thank you.\
\
[![@sairfan1](https://avatars.githubusercontent.com/u/12863181?u=6bf984375966f281cea06163e70913d13ad49e30&v=4)sairfan1](https://github.com/sairfan1) [Feb 2](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-15676292)\
\
I'm new to seeed studio products, I want to know if you also provide code for ESP-IDF?\
\
1\
\
1 reply\
\
[![@limengdu](https://avatars.githubusercontent.com/u/37475446?u=59cd0da53c3402c1e7d19bb91592fac1339c5d1e&v=4)](https://github.com/limengdu)\
\
[limengdu](https://github.com/limengdu) [Mar 11](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-16079006)\
\
Member\
\
Our tutorials and Wiki documentation are primarily geared toward beginners, so the main development platforms we support are Arduino and PlatformIO. For ESP-IDF, we generally don't build dedicated tutorial content around it unless a specific project requires the IDF environment exclusively.\
\
That said, Espressif has already provided excellent and comprehensive ESP-IDF documentation and development resources. Since our XIAO ESP32 series products use standard Espressif chips, you can fully rely on Espressif's official documentation for ESP-IDF development:\
\
[https://docs.espressif.com/projects/esp-idf/en/latest/](https://docs.espressif.com/projects/esp-idf/en/latest/)\
\
For hardware pin mapping, you can refer to the pinout diagrams on the corresponding product pages in our Wiki and map them to your ESP-IDF GPIO configurations accordingly.\
\
[![@akhilgupta1002](https://avatars.githubusercontent.com/u/108977190?u=cff24dda635c752f5539f3aa7b81d5eaa8f06a54&v=4)akhilgupta1002](https://github.com/akhilgupta1002) [Feb 9](https://github.com/Seeed-Studio/wiki-documents/discussions/548#discussioncomment-15744275)\
\
i want to read qr code with helop esp32s3 sense and want to display the content of qr on display .but issue is that no such library is present in arduino for reading the qr code.What should i do?\
\
1\
\
0 replies\
\
WritePreview\
\
[Styling with Markdown is supported](https://guides.github.com/features/mastering-markdown/ "Styling with Markdown is supported")\
\
[Sign in with GitHub](https://giscus.app/api/oauth/authorize?redirect_uri=https%3A%2F%2Fwiki.seeedstudio.com%2Fxiao_esp32s3_camera_usage%2F%23comments)\
\
- [Getting Started](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#getting-started)\
  - [Installation of antenna](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#installation-of-antenna)\
  - [Installation of expansion boards (for Sense)](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#installation-of-expansion-boards-for-sense)\
  - [Prepare the microSD card](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#prepare-the-microsd-card)\
  - [Camera slot circuit design for expansion boards](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#camera-slot-circuit-design-for-expansion-boards)\
  - [Turn on the PSRAM option](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#turn-on-the-psram-option)\
- [Camera Library Overview](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#camera-library-overview)\
  - [Part I: esp\_camera.h](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#part-i-esp_camerah)\
  - [Part II: img\_converters.h](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#part-ii-img_convertersh)\
  - [Part III: app\_httpd.cpp](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#part-iii-app_httpdcpp)\
- [Taking photos with the camera](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#taking-photos-with-the-camera)\
  - [Program annotation](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#program-annotation)\
- [Project I: Making a handheld camera](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#project-i-making-a-handheld-camera)\
  - [Preliminary Preparation](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#preliminary-preparation)\
  - [Specific operation](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#specific-operation)\
  - [Program annotation](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#program-annotation-1)\
- [Record short videos and save to microSD card](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#record-short-videos-and-save-to-microsd-card)\
  - [Program annotation](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#program-annotation-2)\
- [Project II: Video Streaming](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#project-ii-video-streaming)\
- [OV5640 AutoFocus](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#ov5640-autofocus)\
  - [Hadware Preparation](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#hadware-preparation)\
  - [Software Preparation](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#software-preparation)\
    - [Method 1](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#method-1)\
  - [Results Chart](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#results-chart)\
    - [Method 2](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#method-2)\
- [Troubleshooting](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#troubleshooting)\
  - [Q1: When XIAO ESP32S3 Sense and Round Display are used together, do I have to cut the J3 pin? Which SD card slot can be used?](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#q1-when-xiao-esp32s3-sense-and-round-display-are-used-together-do-i-have-to-cut-the-j3-pin-which-sd-card-slot-can-be-used)\
- [Tech Support & Product Discussion](https://wiki.seeedstudio.com/xiao_esp32s3_camera_usage/#tech-support--product-discussion)