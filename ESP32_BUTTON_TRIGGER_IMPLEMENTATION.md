# ESP32 D13 Button Trigger with Face Recognition Integration

## Problem
The ESP button trigger is failing because the Django server cannot capture images from the ESP32 camera. The solution is to have the **ESP32 capture and send the image directly** in the button trigger request.

## Solution Overview

When the D13 button is pressed on the ESP32:
1. ✅ Capture image from the camera
2. ✅ Encode it as base64 JPEG
3. ✅ Send it to Django endpoint with face authentication
4. ✅ Receive authentication result
5. ✅ Display result and activate motor if authentication passes

## ESP32 Implementation

Add this code to your ESP32 sketch to handle D13 button presses:

```cpp
#include <WiFi.h>
#include <WebServer.h>
#include "esp_camera.h"
#include <HTTPClient.h>
#include "mbedtls/base64.h"

// ===========================
// Configuration
// ===========================
const char* SSID = "SIR";
const char* PASSWORD = "1234567809";
const char* DJANGO_SERVER = "http://10.205.103.185:8000";  // Update with your Django server IP
const int BUTTON_PIN = 13;  // D13 button pin
const int DEBOUNCE_DELAY = 200;  // Debounce delay in ms

// Global variables
unsigned long lastButtonPress = 0;
volatile bool buttonPressed = false;

// ===========================
// Button Interrupt Handler
// ===========================
void IRAM_ATTR handleButtonPress() {
  unsigned long currentTime = millis();
  if (currentTime - lastButtonPress > DEBOUNCE_DELAY) {
    lastButtonPress = currentTime;
    buttonPressed = true;
  }
}

// ===========================
// Setup Function
// ===========================
void setup() {
  Serial.begin(115200);
  
  // Initialize button pin
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(BUTTON_PIN), handleButtonPress, FALLING);
  
  // Initialize WiFi and camera as usual...
  // (Your existing WiFi and camera setup code here)
  
  Serial.println("D13 Button trigger initialized");
  Serial.println("Press D13 button to trigger face authentication");
}

// ===========================
// Capture and Send Image Function
// ===========================
void sendButtonTriggerWithImage() {
  Serial.println("\n╔════════════════════════════════════════════╗");
  Serial.println("║   D13 BUTTON PRESSED - CAPTURING IMAGE    ║");
  Serial.println("╚════════════════════════════════════════════╝");
  
  // Capture frame
  camera_fb_t *fb = esp_camera_fb_get();
  if (!fb) {
    Serial.println("❌ Camera capture failed");
    return;
  }
  
  Serial.printf("📷 Frame captured: %u bytes\n", fb->len);
  
  // Encode to base64
  size_t encLen = 0;
  unsigned char *encBuf = (unsigned char*)malloc(fb->len * 4 / 3 + 4);
  if (!encBuf) {
    Serial.println("❌ Failed to allocate memory for base64");
    esp_camera_fb_return(fb);
    return;
  }
  
  int ret = mbedtls_base64_encode(encBuf, fb->len * 4 / 3 + 4, &encLen, fb->buf, fb->len);
  if (ret != 0) {
    Serial.println("❌ Base64 encoding failed");
    free(encBuf);
    esp_camera_fb_return(fb);
    return;
  }
  
  String imageBase64 = String((char*)encBuf);
  Serial.printf("✅ Image encoded: %u bytes\n", imageBase64.length());
  
  // Create JSON payload
  String jsonPayload = "{";
  jsonPayload += "\"device_id\":\"ESP32-CAM-001\",";
  jsonPayload += "\"captured_image\":\"" + imageBase64 + "\"";
  jsonPayload += "}";
  
  // Send to Django
  sendToAPI("/api/esp-button-trigger/", jsonPayload);
  
  // Cleanup
  free(encBuf);
  esp_camera_fb_return(fb);
  
  Serial.println("✅ Button trigger request sent\n");
}

// ===========================
// API Communication Function
// ===========================
void sendToAPI(const char* endpoint, const String& jsonPayload) {
  HTTPClient http;
  String url = String(DJANGO_SERVER) + endpoint;
  
  Serial.println("\n[HTTP REQUEST]");
  Serial.printf("URL: %s\n", url.c_str());
  Serial.printf("Payload size: %u bytes\n", jsonPayload.length());
  
  http.begin(url);
  http.addHeader("Content-Type", "application/json");
  
  int httpResponseCode = http.POST(jsonPayload);
  
  Serial.printf("[HTTP RESPONSE] Status: %d\n", httpResponseCode);
  
  if (httpResponseCode > 0) {
    String response = http.getString();
    Serial.printf("Response: %s\n", response.c_str());
    
    // Parse response for authentication result
    if (response.indexOf("\"result\":\"pass\"") != -1) {
      Serial.println("\n✅ AUTHENTICATION PASSED!");
      Serial.println("🔌 PIN D15 should be activated by server");
    } else if (response.indexOf("\"result\":\"uncertain\"") != -1) {
      Serial.println("\n⚠️ UNCERTAIN MATCH");
    } else {
      Serial.println("\n❌ AUTHENTICATION FAILED");
    }
  } else {
    Serial.printf("❌ HTTP Error: %s\n", http.errorToString(httpResponseCode).c_str());
  }
  
  http.end();
}

// ===========================
// Main Loop
// ===========================
void loop() {
  // Check if button was pressed
  if (buttonPressed) {
    buttonPressed = false;
    sendButtonTriggerWithImage();
  }
  
  delay(100);
}
```

## Integration Steps

### 1. Add Required Libraries
Make sure you have these in your ESP32 sketch:
```cpp
#include <WiFi.h>
#include <HTTPClient.h>
#include "esp_camera.h"
#include "mbedtls/base64.h"  // For base64 encoding
```

### 2. Update Configuration
```cpp
const char* DJANGO_SERVER = "http://YOUR_DJANGO_IP:8000";  // Set to your server IP
const char* SSID = "Your_WiFi";
const char* PASSWORD = "Your_Password";
```

### 3. Wire D13 Button
- D13 → Button switch
- Other side of button → GND
- Add 10kΩ pull-up resistor (or use INPUT_PULLUP mode as shown)

### 4. Test the Integration

1. **Upload the code to ESP32**
2. **Open Serial Monitor** (115200 baud)
3. **Wait for WiFi to connect**
4. **Press the D13 button**
5. **Check Django server logs** - you should see:
   ```
   [BUTTON TRIGGER] ESP32 Button Pressed
   [BUTTON TRIGGER] Image captured from camera
   [BUTTON TRIGGER] Starting face recognition...
   [BUTTON TRIGGER] Face recognition result: pass
   ```

## Expected Flow

When button is pressed:

1. **ESP32 Side**:
   ```
   D13 BUTTON PRESSED - CAPTURING IMAGE
   📷 Frame captured: 15234 bytes
   ✅ Image encoded: 20312 bytes
   [HTTP REQUEST]
   [HTTP RESPONSE] Status: 200
   ✅ AUTHENTICATION PASSED!
   ```

2. **Django Server**:
   ```
   [BUTTON TRIGGER] ESP32 Button Pressed
   [BUTTON TRIGGER] Image captured from camera
   [BUTTON TRIGGER] Starting face recognition...
   [BUTTON TRIGGER] Face recognition result: pass
   [BUTTON TRIGGER] ✅ Authentication PASSED - Activating PIN D15
   [BUTTON TRIGGER] PIN D15 activation result: {'success': True, ...}
   ```

3. **Web Browser**:
   ```
   Modal shows: ✅ Authentication Successful!
   User: [Recognized Name]
   Similarity: 95%
   🔌 PIN D15 Activated for 10 seconds
   ```

## Troubleshooting

### Issue: "Unable to capture image. ESP32 should send captured_image in request payload"

**Solution**: 
- Make sure the ESP32 is sending the image in the JSON payload
- Verify the base64 encoding is working
- Check that the image size isn't too large

### Issue: "Timeout" when sending to Django

**Solution**:
- Check Django server is running: `python manage.py runserver 0.0.0.0:8000`
- Verify network connectivity between ESP32 and Django server
- Check firewall isn't blocking the request
- Update `DJANGO_SERVER` IP address in the code

### Issue: "Face not recognized"

**Solution**:
- Ensure users are registered in the Django database with face images
- Test face recognition with the web authenticate button first
- Check camera lighting and angle
- Increase the similarity threshold if needed

## Notes

- Image encoding happens on the ESP32, reducing server load
- Base64 payload will be ~3-4x larger than raw JPEG
- Consider WiFi signal strength for faster transmission
- You can reduce JPEG quality on ESP32 to speed up transmission:
  ```cpp
  sensor->set_quality(sensor, 30);  // 0-63, higher = better quality
  ```

