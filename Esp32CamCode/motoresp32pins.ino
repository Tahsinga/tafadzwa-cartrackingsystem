#include <WiFi.h>
#include <WebServer.h>

// ===========================
// WiFi Configuration - UPDATE THESE
// ===========================
const char* SSID = "TASHINGA";
const char* PASSWORD = "1234567890";
const int WEB_PORT = 80;

// ===========================
// Motor Pin Configuration - CHANGE THESE IF NEEDED
// ===========================
const int MOTOR_PIN_1 = 12;  // First motor pin
const int MOTOR_PIN_2 = 13;  // Second motor pin
const int MOTOR_DURATION = 5000;  // Duration in milliseconds (5 seconds)

// ===========================
// Global Variables
// ===========================
WebServer server(WEB_PORT);
unsigned long motorStartTime = 0;
bool motorActive = false;

// ===========================
// Motor Control Functions
// ===========================
void activateMotor() {
  Serial.println("\n╔════════════════════════════════╗");
  Serial.println("║   MOTOR ACTIVATION COMMAND    ║");
  Serial.println("╚════════════════════════════════╝");
  Serial.print("[GPIO ");
  Serial.print(MOTOR_PIN_1);
  Serial.println("] → HIGH ✓");
  Serial.print("[GPIO ");
  Serial.print(MOTOR_PIN_2);
  Serial.println("] → HIGH ✓");
  digitalWrite(MOTOR_PIN_1, HIGH);
  digitalWrite(MOTOR_PIN_2, HIGH);
  motorActive = true;
  motorStartTime = millis();
  Serial.println("⏱️  Duration: 5 seconds");
  Serial.println("✅ MOTORS RUNNING\n");
}

void deactivateMotor() {
  Serial.println("\n╔════════════════════════════════╗");
  Serial.println("║   MOTOR DEACTIVATION (STOP)  ║");
  Serial.println("╚════════════════════════════════╝");
  Serial.print("[GPIO ");
  Serial.print(MOTOR_PIN_1);
  Serial.println("] → LOW");
  Serial.print("[GPIO ");
  Serial.print(MOTOR_PIN_2);
  Serial.println("] → LOW");
  digitalWrite(MOTOR_PIN_1, LOW);
  digitalWrite(MOTOR_PIN_2, LOW);
  motorActive = false;
  Serial.println("⛔ MOTORS STOPPED\n");
}

// ===========================
// HTTP Request Handlers
// ===========================
void handleMotorActivate() {
  Serial.println("\n╔════════════════════════════════╗");
  Serial.println("║  🔴 MOTOR REQUEST RECEIVED    ║");
  Serial.println("╚════════════════════════════════╝");
  Serial.print("Client IP: ");
  Serial.println(server.client().remoteIP());
  Serial.println("Method: POST or GET");
  Serial.println("Endpoint: /motor/activate");
  activateMotor();
  server.send(200, "application/json", "{\"status\":\"Motor activated for 5 seconds\",\"pin1\":" + String(MOTOR_PIN_1) + ",\"pin2\":" + String(MOTOR_PIN_2) + "}");
  Serial.println("✓ Response sent (HTTP 200 OK)");
}

void handleStatus() {
  Serial.println("\n[STATUS] Status request received");
  String status = motorActive ? "active" : "inactive";
  String response = "{\"status\":\"" + status + "\",\"pin1\":" + String(MOTOR_PIN_1) + ",\"pin2\":" + String(MOTOR_PIN_2) + ",\"duration\":" + String(MOTOR_DURATION) + "}";
  server.send(200, "application/json", response);
}

void handleNotFound() {
  String path = server.uri();
  Serial.println("\n[ERROR] Invalid endpoint requested!");
  Serial.print("  Method: ");
  if (server.method() == HTTP_GET) Serial.println("GET");
  else if (server.method() == HTTP_POST) Serial.println("POST");
  else Serial.println(server.method());
  Serial.print("  Path: ");
  Serial.println(path);
  Serial.print("  Client IP: ");
  Serial.println(server.client().remoteIP());
  
  // Provide helpful error message
  String response = "{\"error\":\"Endpoint not found\",\"requested\":\"" + path + "\",\"available\":[\"GET /motor/status\",\"POST /motor/activate\",\"GET /motor/activate\"]}";
  server.send(404, "application/json", response);
}

// ===========================
// Setup
// ===========================
void setup() {
  Serial.begin(115200);
  delay(1000);

  Serial.println("\n\n");
  Serial.println("╔═══════════════════════════════════════╗");
  Serial.println("║   ESP32 MOTOR CONTROL SYSTEM v1.0    ║");
  Serial.println("╚═══════════════════════════════════════╝");

  // Initialize motor pins as outputs
  pinMode(MOTOR_PIN_1, OUTPUT);
  pinMode(MOTOR_PIN_2, OUTPUT);
  digitalWrite(MOTOR_PIN_1, LOW);
  digitalWrite(MOTOR_PIN_2, LOW);

  Serial.println("\n[PINS INITIALIZED]");
  Serial.print("  • Motor Pin 1: GPIO ");
  Serial.println(MOTOR_PIN_1);
  Serial.print("  • Motor Pin 2: GPIO ");
  Serial.println(MOTOR_PIN_2);
  Serial.print("  • Duration: ");
  Serial.print(MOTOR_DURATION / 1000);
  Serial.println("s");
  Serial.println("  • Current State: OFF (LOW)");

  // Connect to WiFi
  Serial.println("\n[WIFI CONNECTION]");
  Serial.print("  Connecting to: ");
  Serial.println(SSID);
  
  WiFi.mode(WIFI_STA);
  WiFi.begin(SSID, PASSWORD);

  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }

  Serial.println();
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("  ✓ WiFi Status: CONNECTED");
    Serial.println("\n╔═══════════════════════════════════════╗");
    Serial.println("║      📡 IP ADDRESS (IMPORTANT)       ║");
    Serial.print("║  http://");
    Serial.print(WiFi.localIP());
    Serial.println("/motor/activate    ║");
    Serial.println("╚═══════════════════════════════════════╝");
  } else {
    Serial.println("  ✗ WiFi Status: FAILED (retrying...)");
  }

  // Setup HTTP endpoints - both GET and POST
  server.on("/motor/activate", HTTP_POST, handleMotorActivate);
  server.on("/motor/activate", HTTP_GET, handleMotorActivate);
  server.on("/motor/status", HTTP_GET, handleStatus);
  server.on("/motor/status", HTTP_POST, handleStatus);
  server.onNotFound(handleNotFound);

  server.begin();
  
  Serial.println("\n[WEB SERVER]");
  Serial.println("  ✓ HTTP Server Started on Port 80");
  Serial.println("  • GET  /motor/activate  → Activate motors");
  Serial.println("  • POST /motor/activate  → Activate motors");
  Serial.println("  • GET  /motor/status    → Check status");
  Serial.println("  • POST /motor/status    → Check status");
  
  Serial.println("\n╔═══════════════════════════════════════╗");
  Serial.println("║   ⏳ WAITING FOR COMMAND...          ║");
  Serial.println("╚═══════════════════════════════════════╝\n");
}

// ===========================
// Main Loop
// ===========================
unsigned long lastStatusPrint = 0;

void loop() {
  server.handleClient();

  // Check if motor duration has elapsed
  if (motorActive && (millis() - motorStartTime >= MOTOR_DURATION)) {
    deactivateMotor();
  }

  // Print status every 3 seconds when waiting
  if (!motorActive && (millis() - lastStatusPrint >= 3000)) {
    lastStatusPrint = millis();
    Serial.println("[READY] Waiting for motor activation command...");
    Serial.print("  GPIO ");
    Serial.print(MOTOR_PIN_1);
    Serial.println(": LOW (OFF)");
    Serial.print("  GPIO ");
    Serial.print(MOTOR_PIN_2);
    Serial.println(": LOW (OFF)");
    Serial.println("  Send POST to: /motor/activate");
    Serial.println();
  }

  // Show countdown when motor is active
  if (motorActive) {
    unsigned long elapsed = millis() - motorStartTime;
    unsigned long remaining = MOTOR_DURATION - elapsed;
    if (remaining > 0) {
      unsigned long seconds = remaining / 1000;
      Serial.print("[RUNNING] Time remaining: ");
      Serial.print(seconds);
      Serial.println("s");
      delay(500); // Print every 0.5 seconds during motor run
    }
  }
}
