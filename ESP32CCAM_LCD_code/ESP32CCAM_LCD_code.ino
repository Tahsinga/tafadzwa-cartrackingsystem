#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <TinyGPSPlus.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

// WiFi credentials
#define WIFI_SSID "TASHINGA"
#define WIFI_PASSWORD "1234567890"

// Server settings
#define SERVER_URL "http://172.16.14.237:8000/api/report-location/"
#define DEVICE_ID "Car000001"

#define SDA_PIN 14
#define SCL_PIN 15

// Timing
unsigned long lastSendTime = 0;
const unsigned long SEND_INTERVAL = 5000; // Send every 5 seconds

LiquidCrystal_I2C lcd(0x27, 16, 2);

TinyGPSPlus gps;

HardwareSerial gpsSerial(1);

void setup() {

  Serial.begin(115200);

  Wire.begin(SDA_PIN, SCL_PIN);

  lcd.init();
  lcd.backlight();

  lcd.setCursor(0,0);
  lcd.print("GPS Starting...");

  gpsSerial.begin(9600, SERIAL_8N1, 3, -1);
  
  // Connect to WiFi
  connectToWiFi();
}

void loop() {

  while (gpsSerial.available()) {
    char c = gpsSerial.read();
    gps.encode(c);
  }

  if (gps.location.isUpdated()) {

    float lat = gps.location.lat();
    float lng = gps.location.lng();
    float speed = gps.speed.kmph(); // Speed in km/h

    // Print GPS data to Serial Terminal
    Serial.println("\n=== GPS DATA UPDATED ===");
    Serial.print("Latitude:  ");
    Serial.println(lat, 6);
    Serial.print("Longitude: ");
    Serial.println(lng, 6);
    Serial.print("Speed: ");
    Serial.println(speed, 2);
    Serial.print("Satellites: ");
    Serial.println(gps.satellites.value());
    Serial.print("HDOP: ");
    Serial.println(gps.hdop.value());
    Serial.println("=======================\n");

    lcd.clear();

    lcd.setCursor(0,0);
    lcd.print("Lat:");
    lcd.print(lat,4);

    lcd.setCursor(0,1);
    lcd.print("Lng:");
    lcd.print(lng,4);

    // Send data to server every SEND_INTERVAL milliseconds
    if (millis() - lastSendTime >= SEND_INTERVAL) {
      sendLocationToServer(lat, lng, speed);
      lastSendTime = millis();
    }
  }
}

void connectToWiFi() {
  Serial.println("\n\nStarting WiFi connection...");
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("WiFi Connect...");
  
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\nWiFi connected!");
    Serial.print("IP address: ");
    Serial.println(WiFi.localIP());
    lcd.clear();
    lcd.setCursor(0, 0);
    lcd.print("WiFi OK");
    delay(1000);
  } else {
    Serial.println("\nFailed to connect to WiFi");
    lcd.clear();
    lcd.setCursor(0, 0);
    lcd.print("WiFi FAIL");
    delay(1000);
  }
}

void sendLocationToServer(float lat, float lng, float speed) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi not connected, skipping location send");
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
  
  Serial.print("Sending: ");
  Serial.println(jsonString);
  
  http.begin(SERVER_URL);
  http.addHeader("Content-Type", "application/json");
  
  int httpResponseCode = http.POST(jsonString);
  
  if (httpResponseCode > 0) {
    String response = http.getString();
    Serial.print("Response code: ");
    Serial.println(httpResponseCode);
    Serial.print("Response: ");
    Serial.println(response);
  } else {
    Serial.print("Error on sending POST: ");
    Serial.println(httpResponseCode);
  }
  
  http.end();
}