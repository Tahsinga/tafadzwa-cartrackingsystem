#include <TinyGPSPlus.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <WebServer.h>

// GPS Configuration
TinyGPSPlus gps;
HardwareSerial gpsSerial(1);

// WiFi Configuration - UPDATE THESE
const char* SSID = "TASHINGA";              // Change this
const char* PASSWORD = "1234567890";      // Change this
const char* SERVER_URL = "http://172.16.9.17:8000";  // Your Django server IP:port
const char* DEVICE_ID = "esp32_cam_gps_1";     // Unique device identifier
const char* API_TOKEN = "";                  // Optional API token

// Pin Configuration
const int PIN_D15 = 15;  // GPIO pin for relay/solenoid control
const int BUTTON_PIN = 13; // GPIO pin for physical trigger button
const char* AUTH_DRIVER_ID = ""; // Optional driver ID for button-trigger authentication
volatile unsigned long pinActivationTime = 0;
volatile bool pinActivationActive = false;

// Button state tracking
int lastButtonState = HIGH;
unsigned long lastButtonStableTime = 0;

// Timing
unsigned long lastDisplay = 0;
unsigned long lastSend = 0;
unsigned long lastButtonCheck = 0;
unsigned long lastButtonPressTime = 0;
const unsigned long SEND_INTERVAL = 10000;   // Send data every 10 seconds (increased from 3)
const unsigned long DISPLAY_INTERVAL = 2000; // Display info every 2 seconds
const unsigned long PIN_ACTIVATION_DURATION = 10000; // 10 seconds
const unsigned long BUTTON_DEBOUNCE_MS = 50;
const unsigned long BUTTON_COOLDOWN_MS = 2000;

// Web Server
WebServer server(80);

void setup() {
  Serial.begin(115200);
  delay(1000);

  // Initialize Pin D15
  pinMode(PIN_D15, OUTPUT);
  digitalWrite(PIN_D15, LOW);  // Start with pin OFF
  Serial.println("\n[PIN D15] Initialized as OUTPUT (LOW)");

  // Initialize button input on D13 (active LOW, D13 connected to GND when pressed)
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  Serial.print("[BUTTON] D13 initialized as INPUT_PULLUP (active LOW)");
  if (strlen(AUTH_DRIVER_ID) > 0) {
    Serial.print(" (driver_id=");
    Serial.print(AUTH_DRIVER_ID);
    Serial.print(")");
  }
  Serial.println("");

  // Initialize GPS
  gpsSerial.begin(9600, SERIAL_8N1, 16, 17);

  Serial.println("\n=================================");
  Serial.println("   ESP32 GPS + WiFi Tracker");
  Serial.println("   + Pin D15 Control Server");
  Serial.println("=================================");
  
  // Connect to WiFi
  connectToWiFi();
  
  // Setup Web Server endpoints
  setupWebServer();
  
  Serial.println("Waiting for GPS fix...\n");
}

void setupWebServer() {
  // Endpoint to activate pin D15
  server.on("/activate-pin-d15", HTTP_POST, handleActivatePinD15);
  server.on("/activate-pin-d15", HTTP_GET, handleActivatePinD15);  // Allow GET for testing
  
  // Endpoint for status check
  server.on("/status", HTTP_GET, handleStatus);
  
  // Endpoint for pin relay
  server.on("/motor/activate", HTTP_POST, handleMotorActivate);  // For motor control compatibility
  
  server.onNotFound(handleNotFound);
  server.begin();
  
  Serial.print("[WEB SERVER] Started on http://");
  Serial.print(WiFi.localIP());
  Serial.println(":80");
  Serial.println("[WEB SERVER] Endpoints:");
  Serial.println("  POST /activate-pin-d15  - Activate pin D15 for 10 seconds");
  Serial.println("  GET  /status             - Get device status");
  Serial.println("  POST /motor/activate     - Motor control (relayed to pin D15)");
}

void checkButtonInput() {
  unsigned long now = millis();
  if (now - lastButtonCheck < BUTTON_DEBOUNCE_MS) {
    return;
  }
  lastButtonCheck = now;

  int buttonState = digitalRead(BUTTON_PIN);

  // Active LOW button: D13 connected to GND when pressed
  if (buttonState != lastButtonState) {
    Serial.print("[BUTTON] State changed: ");
    Serial.println(buttonState == LOW ? "LOW (pressed)" : "HIGH (released)");
    lastButtonStableTime = now;
    lastButtonState = buttonState;
    return;
  }

  if (buttonState == LOW && !pinActivationActive && now - lastButtonStableTime >= BUTTON_DEBOUNCE_MS && now - lastButtonPressTime > BUTTON_COOLDOWN_MS) {
    lastButtonPressTime = now;
    Serial.println("\n[BUTTON] D13 pressed (active LOW). Sending trigger to server...");
    sendButtonTriggerToServer();
  }
}

void sendButtonTriggerToServer() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[BUTTON] WiFi not connected, reconnecting...");
    connectToWiFi();
  }

  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[BUTTON] Cannot send trigger, WiFi still disconnected");
    return;
  }

  HTTPClient http;
  http.setTimeout(5000);  // 5 second timeout

  String endpoint = String(SERVER_URL) + "/api/esp-button-trigger/";
  Serial.print("[BUTTON] POST to: ");
  Serial.println(endpoint);

  http.begin(endpoint);
  http.addHeader("Content-Type", "application/json");
  http.addHeader("Connection", "close");

  String payload = "{\"device_id\": \"" + String(DEVICE_ID) + "\"}";
  if (strlen(AUTH_DRIVER_ID) > 0) {
    payload = "{\"driver_id\": \"" + String(AUTH_DRIVER_ID) + "\"}";
  }

  int httpResponseCode = http.POST(payload);
  Serial.print("[BUTTON] HTTP Code: ");
  Serial.println(httpResponseCode);

  if (httpResponseCode > 0) {
    String response = http.getString();
    Serial.print("[BUTTON] Server response: ");
    Serial.println(response);
  } else {
    Serial.print("[BUTTON] HTTP Error: ");
    Serial.println(http.errorToString(httpResponseCode));
    Serial.print("[BUTTON] Error response: ");
    Serial.println(http.getString());
  }

  http.end();
  delay(100);  // Small delay
}


void handleActivatePinD15() {
  Serial.println("\n╔════════════════════════════════════════╗");
  Serial.println("║      🔌 PIN D15 ACTIVATION REQUEST    ║");
  Serial.println("╚════════════════════════════════════════╝");
  Serial.println("[PIN D15] Received activation request");
  
  // Activate pin D15
  digitalWrite(PIN_D15, HIGH);
  pinActivationActive = true;
  pinActivationTime = millis();
  
  Serial.println("[PIN D15] ✅ PIN SET TO HIGH");
  Serial.print("[PIN D15] Duration: ");
  Serial.print(PIN_ACTIVATION_DURATION / 1000);
  Serial.println(" seconds");
  
  // Send response
  StaticJsonDocument<128> doc;
  doc["status"] = "success";
  doc["message"] = "Pin D15 activated for 10 seconds";
  doc["pin"] = PIN_D15;
  doc["duration_ms"] = PIN_ACTIVATION_DURATION;
  
  String response;
  serializeJson(doc, response);
  
  server.send(200, "application/json", response);
  Serial.println("[PIN D15] Response sent to client");
  Serial.println("╚════════════════════════════════════════╝\n");
}

void handleMotorActivate() {
  // Relay to pin D15 activation (same as pin activation)
  Serial.println("\n[MOTOR] Relaying to PIN D15...");
  handleActivatePinD15();
}

void handleStatus() {
  StaticJsonDocument<256> doc;
  doc["device_id"] = DEVICE_ID;
  doc["pin_d15"] = digitalRead(PIN_D15) ? "HIGH" : "LOW";
  doc["pin_d15_active"] = pinActivationActive;
  doc["wifi_status"] = WiFi.status() == WL_CONNECTED ? "connected" : "disconnected";
  doc["ip_address"] = WiFi.localIP().toString();
  
  if (gps.location.isValid()) {
    doc["gps_status"] = "fixed";
    doc["lat"] = gps.location.lat();
    doc["lng"] = gps.location.lng();
  } else {
    doc["gps_status"] = "searching";
  }
  
  String response;
  serializeJson(doc, response);
  
  server.send(200, "application/json", response);
}

void handleNotFound() {
  StaticJsonDocument<128> doc;
  doc["error"] = "Not Found";
  doc["message"] = "Endpoint not recognized";
  
  String response;
  serializeJson(doc, response);
  
  server.send(404, "application/json", response);
}

void connectToWiFi() {
  Serial.print("Connecting to WiFi: ");
  Serial.println(SSID);
  
  WiFi.mode(WIFI_STA);
  WiFi.begin(SSID, PASSWORD);
  
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\n✓ WiFi Connected!");
    Serial.print("IP Address: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("\n✗ WiFi Connection Failed");
  }
}

void sendLocationToServer(double latitude, double longitude, double speed, double altitude) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("⚠ WiFi not connected, reconnecting...");
    connectToWiFi();
    if (WiFi.status() != WL_CONNECTED) {
      Serial.println("❌ WiFi reconnection failed, skipping send");
      return;
    }
  }

  HTTPClient http;

  // Set timeout to prevent hanging
  http.setTimeout(5000);  // 5 second timeout

  // Prepare JSON payload
  StaticJsonDocument<256> doc;
  doc["device_id"] = DEVICE_ID;
  doc["lat"] = latitude;
  doc["lng"] = longitude;
  doc["speed"] = speed;
  doc["altitude"] = altitude;
  doc["accuracy"] = 5.0;  // Estimated accuracy in meters

  if (API_TOKEN && strlen(API_TOKEN) > 0) {
    doc["api_token"] = API_TOKEN;
  }

  String payload;
  serializeJson(doc, payload);

  String endpoint = String(SERVER_URL) + "/api/report-location/";
  Serial.print("[SENDING] POST to: ");
  Serial.println(endpoint);
  Serial.print("[PAYLOAD] ");
  Serial.println(payload);

  http.begin(endpoint);
  http.addHeader("Content-Type", "application/json");
  http.addHeader("Connection", "close");  // Close connection after request

  if (API_TOKEN && strlen(API_TOKEN) > 0) {
    http.addHeader("X-API-TOKEN", API_TOKEN);
  }

  int httpResponseCode = http.POST(payload);

  Serial.print("[RESPONSE] HTTP Code: ");
  Serial.println(httpResponseCode);

  if (httpResponseCode > 0) {
    String response = http.getString();
    Serial.print("[SUCCESS] ");
    Serial.println(response);
  } else {
    Serial.print("[ERROR] HTTP Error: ");
    Serial.println(http.errorToString(httpResponseCode));
    Serial.print("[ERROR] Response: ");
    Serial.println(http.getString());
  }

  http.end();
  delay(100);  // Small delay to prevent overwhelming the server
}

void loop() {
  // Handle incoming web requests
  server.handleClient();

  // Read button input on D13
  checkButtonInput();
  
  // Check if pin activation duration has expired
  if (pinActivationActive && (millis() - pinActivationTime > PIN_ACTIVATION_DURATION)) {
    digitalWrite(PIN_D15, LOW);
    pinActivationActive = false;
    
    Serial.println("\n╔════════════════════════════════════════╗");
    Serial.println("║      ✅ PIN D15 DEACTIVATED           ║");
    Serial.println("╚════════════════════════════════════════╝");
    Serial.print("[PIN D15] Duration completed (");
    Serial.print(PIN_ACTIVATION_DURATION / 1000);
    Serial.println(" seconds) - PIN SET TO LOW\n");
  }
  
  // Read GPS data
  while (gpsSerial.available()) {
    char c = gpsSerial.read();
    gps.encode(c);
  }

  // Display info every 2 seconds
  if (millis() - lastDisplay > DISPLAY_INTERVAL) {
    lastDisplay = millis();

    Serial.println("\n=================================");
    Serial.println("         GPS INFORMATION");
    Serial.println("=================================");
    
    // Pin Status
    Serial.print("Pin D15 Status:  ");
    if (pinActivationActive) {
      Serial.print("HIGH (");
      Serial.print(PIN_ACTIVATION_DURATION - (millis() - pinActivationTime));
      Serial.println("ms remaining)");
    } else {
      Serial.println("LOW (inactive)");
    }

    // ---------------- LOCATION ----------------
    if (gps.location.isValid()) {
      Serial.print("Latitude:        ");
      Serial.println(gps.location.lat(), 6);

      Serial.print("Longitude:       ");
      Serial.println(gps.location.lng(), 6);

      Serial.print("Altitude (m):    ");
      Serial.println(gps.altitude.meters());

      Serial.print("Course (deg):    ");
      Serial.println(gps.course.deg());

      Serial.print("Speed (km/h):    ");
      Serial.println(gps.speed.kmph());

      Serial.print("WiFi Status:     ");
      if (WiFi.status() == WL_CONNECTED) {
        Serial.println("Connected ✓");
      } else {
        Serial.println("Disconnected ✗");
      }

    } else {
      Serial.println("Location:        NOT AVAILABLE");
      Serial.println("WiFi Status:     ");
      if (WiFi.status() == WL_CONNECTED) {
        Serial.println("Connected ✓");
      } else {
        Serial.println("Disconnected ✗");
      }
    }

    // ---------------- DATE ----------------
    if (gps.date.isValid()) {
      Serial.print("Date:            ");
      Serial.print(gps.date.day());
      Serial.print("/");
      Serial.print(gps.date.month());
      Serial.print("/");
      Serial.println(gps.date.year());
    } else {
      Serial.println("Date:            NOT AVAILABLE");
    }

    // ---------------- TIME ----------------
    if (gps.time.isValid()) {
      Serial.print("Time (UTC):      ");

      if (gps.time.hour() < 10) Serial.print("0");
      Serial.print(gps.time.hour());
      Serial.print(":");
      if (gps.time.minute() < 10) Serial.print("0");
      Serial.print(gps.time.minute());
      Serial.print(":");
      if (gps.time.second() < 10) Serial.print("0");
      Serial.println(gps.time.second());
    } else {
      Serial.println("Time:            NOT AVAILABLE");
    }

    // ---------------- SATELLITES ----------------
    Serial.print("Satellites:      ");
    Serial.println(gps.satellites.value());

    // ---------------- STATUS ----------------
    Serial.println("---------------------------------");
    if (gps.location.isValid()) {
      Serial.println("GPS STATUS: FIXED ✓");
    } else {
      Serial.println("GPS STATUS: SEARCHING...");
    }
    Serial.println("=================================\n");
  }

  // Send data to server every SEND_INTERVAL milliseconds
  if (millis() - lastSend > SEND_INTERVAL) {
    lastSend = millis();

    if (gps.location.isValid() && WiFi.status() == WL_CONNECTED) {
      Serial.println("\n→→→ SENDING DATA TO SERVER ←←←");
      sendLocationToServer(
        gps.location.lat(),
        gps.location.lng(),
        gps.speed.kmph(),
        gps.altitude.meters()
      );
      Serial.println("→→→ DATA SENT ←←←\n");
    } else {
      if (!gps.location.isValid()) {
        Serial.println("⚠ Waiting for GPS fix before sending...");
      }
      if (WiFi.status() != WL_CONNECTED) {
        Serial.println("⚠ WiFi disconnected, attempting reconnect...");
        connectToWiFi();
        if (WiFi.status() != WL_CONNECTED) {
          Serial.println("❌ WiFi reconnection failed");
        }
      }
    }
  }

  // Small delay to prevent overwhelming the system
  delay(10);
}