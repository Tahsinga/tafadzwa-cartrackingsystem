#include <Wire.h>
#include <TinyGPSPlus.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <LiquidCrystal_I2C_Hangul.h>

// WiFi credentials
#define WIFI_SSID "TASHINGA"
#define WIFI_PASSWORD "1234567890"

// Server settings
#define SERVER_URL "http://10.205.103.185:8000/api/report-location/"
#define DEVICE_ID "HIT400CAR_1"

// Timing
unsigned long lastSendTime = 0;
const unsigned long SEND_INTERVAL = 5000; // Send every 5 seconds

TinyGPSPlus gps;
HardwareSerial gpsSerial(1);

// LCD Configuration (16x2 display at address 0x27)
LiquidCrystal_I2C_Hangul lcd(0x27, 16, 2);

void setup() {
  Serial.begin(115200);
  pinMode(2,OUTPUT);
  delay(1000);
  
  Serial.println("\n\n╔════════════════════════════════╗");
  Serial.println("║      GPS TRACKING STARTED       ║");
  Serial.println("╚════════════════════════════════╝\n");
  Serial.print("Device ID: ");
  Serial.println(DEVICE_ID);
  Serial.print("Server: ");
  lcd.init();
  lcd.backlight();
  lcd.setCursor(0, 0);
  lcd.print("GPS TRACKER");
  lcd.setCursor(0, 1);
  lcd.print("Initializing...");
  delay(1000);

  // Initialize (SERVER_URL);
  Serial.println();

  // Initialize GPS serial (RX=16, TX=17 for ESP32)
  gpsSerial.begin(9600, SERIAL_8N1, 16, 17);
  
  Serial.println("Initializing GPS...");
  delay(1000);
  
  // Connect to WiFi
  connectToWiFi();
}

void loop() {
  // Read GPS data
  while (gpsSerial.available()) {
    char c = gpsSerial.read();
    gps.encode(c);
  }

  if (gps.location.isUpdated()) {
    float lat = gps.location.lat();
    float lng = gps.location.lng();
    float speed = gps.speed.kmph(); // Speed in km/h

    // Print GPS data to Serial Terminal
    Serial.println("\n========== GPS UPDATED ==========");
    //SerDisplay data on LCD
    displayGPSDataOnLCD(lat, lng, speed);

    // ial.print("LAT:  ");
    Serial.println(lat, 6);
    Serial.print("LNG:  ");
    Serial.println(lng, 6);
    Serial.print("SPEED: ");
    Serial.print(speed, 2);
    Serial.println(" km/h");
    Serial.println("==================================\n");

    // Send data to server every SEND_INTERVAL milliseconds
    if (millis() - lastSendTime >= SEND_INTERVAL) {
      Serial.println("[SENDING DATA TO SERVER]");
      sendLocationToServer(lat, lng, speed);
      lastSendTime = millis();
    }
  }
}

void connectToWiFi() {
  Serial.println("\n\n================================");
  Serial.println("Starting WiFi connection...");
  Serial.print("SSID: ");
  Serial.println(WIFI_SSID);
  Serial.println("================================\n");
  
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  
  Serial.println();
  
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\n✓ WiFi connected!");
    Serial.print("IP address: ");
    Serial.println(WiFi.localIP());
    Serial.print("Server: ");
    Serial.println(SERVER_URL);
    Serial.println();
    digitalWrite(2, HIGH);
  } else {
    Serial.println("\n❌ Failed to connect to WiFi");
    digitalWrite(2, LOW);
  }
}

void sendLocationToServer(float lat, float lng, float speed) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("❌ WiFi not connected, skipping location send");
    return;
  }

  HTTPClient http;
  
  // Create JSON payload
  StaticJsonDocument<256> doc;
  doc["device_id"] = DEVICE_ID;
  doc["lat"] = lat;
  doc["lng"] = lng;
  doc["speed"] = speed;
  
  String jsonString;
  serializeJson(doc, jsonString);
  
  Serial.println("\n>>> HTTP POST REQUEST <<<");
  Serial.print("URL: ");
  Serial.println(SERVER_URL);
  Serial.print("Payload: ");
  Serial.println(jsonString);
  
  http.begin(SERVER_URL);
  http.addHeader("Content-Type", "application/json");
  
  int httpResponseCode = http.POST(jsonString);
  
  Serial.println("\n>>> HTTP RESPONSE <<<");
  if (httpResponseCode > 0) {
    String response = http.getString();
    Serial.print("✓ Response Code: ");
    Serial.println(httpResponseCode);
    Serial.print("Response Body: ");
    Serial.println(response);
  } else {
    Serial.print("❌ Error Code: ");
    Serial.println(httpResponseCode);
  }
  Serial.println(">>>>>>>>>>>>>>>>>>>>\n");
  
  http.end();
}

void displayGPSDataOnLCD(float lat, float lng, float speed) {
  // Clear LCD and display GPS data
  lcd.clear();
  
  // Line 1: Latitude (shortened for 16-char display)
  lcd.setCursor(0, 0);
  lcd.print("Lat:");
  lcd.print(String(lat, 4));  // Display 4 decimal places
  
  // Line 2: Longitude and Speed
  lcd.setCursor(0, 1);
  lcd.print("Lng:");
  lcd.print(String(lng, 4));
  
  // Alternate display every 3 seconds to show speed
  static unsigned long lastDisplaySwitch = 0;
  static bool showSpeed = false;
  
  if (millis() - lastDisplaySwitch > 3000) {
    showSpeed = !showSpeed;
    lastDisplaySwitch = millis();
  }
  
  if (showSpeed) {
    lcd.clear();
    lcd.setCursor(0, 0);
    lcd.print("Speed:");
    lcd.print(String(speed, 2));
    lcd.print("km/h");
    
    lcd.setCursor(0, 1);
    lcd.print("Lat:");
    lcd.print(String(lat, 4));
  }
}