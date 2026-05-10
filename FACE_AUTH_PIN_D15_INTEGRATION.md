# Face Authentication & Pin D15 Integration Guide

## Overview

This guide explains how the face authentication system automatically triggers Pin D15 on the ESP32 for 10 seconds when a user is successfully authenticated.

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Django Dashboard                         │
│  (Face Authentication UI with fa-user-check button)        │
└────────────────┬────────────────────────────────────────────┘
                 │ Face Image + Auth Click
                 ▼
        ┌─────────────────────────────────────┐
        │  /api/user/authenticate/ endpoint   │
        │  (Face Recognition via DeepFace)    │
        └────────────┬────────────────────────┘
                     │
         (On Success: result == 'pass')
                     │
                     ▼
        ┌──────────────────────────────────────┐
        │  /api/activate-pin-d15/ endpoint     │
        │  (Triggers ESP32 pin control)        │
        └────────────┬──────────────────────────┘
                     │
                     ▼
        ┌──────────────────────────────────────┐
        │   ESP32 Web Server (Port 80)         │
        │  /activate-pin-d15 endpoint          │
        └────────────┬──────────────────────────┘
                     │
                     ▼
        ┌──────────────────────────────────────┐
        │   GPIO Pin D15 → Relay/Solenoid      │
        │   HIGH for 10 seconds, then LOW      │
        └──────────────────────────────────────┘
```

## Component Changes

### 1. ESP32 Code Changes (`ESP32CCAM_LCD_code.ino`)

**What was added:**

- **WebServer Library**: Added to handle incoming HTTP requests
- **Pin D15 Configuration**: GPIO pin initialized as OUTPUT
- **Web Server Endpoints**:
  - `POST /activate-pin-d15` - Activates pin D15 for 10 seconds
  - `GET /status` - Returns device status (GPS, pin state, WiFi)
  - `POST /motor/activate` - Relayed to pin D15 activation

**Pin Control Flow:**
```cpp
// When activation request received:
digitalWrite(PIN_D15, HIGH);      // Turn ON
delay(10000);                     // Wait 10 seconds
digitalWrite(PIN_D15, LOW);       // Turn OFF
```

**ESP32 Web Server Output Example:**
```
[WEB SERVER] Started on http://192.168.137.193:80
[WEB SERVER] Endpoints:
  POST /activate-pin-d15  - Activate pin D15 for 10 seconds
  GET  /status             - Get device status
  POST /motor/activate     - Motor control (relayed to pin D15)
```

### 2. Django Backend Changes

#### New Endpoint: `/api/activate-pin-d15/`

**Location**: `Cartracking/main/views.py`

```python
@csrf_exempt
def activate_pin_d15(request):
    """
    API endpoint to activate pin D15 on ESP32 for 10 seconds
    POST /api/activate-pin-d15/
    
    Configuration: Set ESP32_PIN_D15_IP in settings.py or environment variable
    """
```

**Features:**
- Sends POST request to ESP32 `/activate-pin-d15` endpoint
- Handles timeouts and connection errors gracefully
- Returns JSON response with status and error details
- Configurable ESP32 IP address via `ESP32_PIN_D15_IP` setting

**Configuration:**
```python
# In settings.py
ESP32_PIN_D15_IP = '192.168.137.193'  # Set your ESP32 IP

# OR use environment variable
export ESP32_PIN_D15_IP=192.168.137.193
```

#### URL Configuration

**Location**: `Cartracking/Cartracking/urls.py`

```python
path('api/activate-pin-d15/', views.activate_pin_d15, name='activate_pin_d15'),
```

### 3. Frontend Changes (HTML/JavaScript)

**Location**: `Cartracking/main/templates/home.html`

#### Function: `activateMotorOnAuth()`

Updated to call the new pin D15 endpoint:

```javascript
async function activateMotorOnAuth() {
  const response = await fetch('/api/activate-pin-d15/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': getCookie('csrftoken') || ''
    },
    body: JSON.stringify({})
  });
  
  const data = await response.json();
  
  if (response.ok) {
    console.log("[PIN D15] ✅ PIN D15 ACTIVATED SUCCESSFULLY!");
    showToast("✅ PIN D15 activated for 10 seconds!", "success");
  } else {
    showToast("⚠️ PIN D15 activation failed: " + data.message, "warning");
  }
}
```

#### Trigger Point

When face authentication succeeds (result === 'pass'):

```javascript
if (result.result === 'pass') {
  activateMotorOnAuth();  // Automatically triggered
  
  // Display success message showing PIN D15 activation
  showToast('✅ Authentication passed! PIN D15 activated for 10 seconds!', 'success');
}
```

#### UI Update

Success modal now shows:
```
🔌 PIN D15 Activated for 10 seconds
```

## Installation & Setup

### Step 1: Update ESP32 Code

1. Open `ESP32CCAM_LCD_code.ino` in Arduino IDE
2. Ensure you have these libraries installed:
   - `TinyGPSPlus`
   - `ArduinoJson`
   - `WebServer` (built-in for ESP32)

3. Update WiFi credentials:
   ```cpp
   const char* SSID = "TASHINGA";
   const char* PASSWORD = "1234567890";
   const char* SERVER_URL = "http://172.16.9.17:8000";
   ```

4. Verify pin configuration (default is GPIO 15):
   ```cpp
   const int PIN_D15 = 15;
   ```

5. Upload to ESP32

### Step 2: Configure Django Settings

1. Edit `Cartracking/settings.py` or create `.env` file:

   **Option A: In settings.py**
   ```python
   ESP32_PIN_D15_IP = '192.168.137.193'  # Replace with your ESP32 IP
   ```

   **Option B: Environment variable**
   ```bash
   export ESP32_PIN_D15_IP=192.168.137.193
   ```

2. Restart Django development server:
   ```bash
   python manage.py runserver 0.0.0.0:8000
   ```

### Step 3: Test the Integration

#### Test 1: Direct ESP32 Endpoint

```bash
curl -X POST http://192.168.137.193:80/activate-pin-d15
```

Expected response:
```json
{
  "status": "success",
  "message": "Pin D15 activated for 10 seconds",
  "pin": 15,
  "duration_ms": 10000
}
```

#### Test 2: Django API Endpoint

```bash
curl -X POST http://localhost:8000/api/activate-pin-d15/ \
  -H "Content-Type: application/json" \
  -H "X-CSRFToken: <csrf_token>"
```

#### Test 3: Face Authentication Flow

1. Open dashboard: `http://localhost:8000`
2. Navigate to "User Management & Face Authentication" section
3. Click the **blue user-check button** (📸 icon in top right of camera feed)
4. Allow camera access
5. System captures face and authenticates
6. If authentication passes:
   - ✅ Success message appears
   - 🔌 PIN D15 activates automatically
   - ESP32 serial monitor shows:
     ```
     ╔════════════════════════════════════════╗
     ║      🔌 PIN D15 ACTIVATION REQUEST    ║
     ╚════════════════════════════════════════╝
     [PIN D15] ✅ PIN SET TO HIGH
     [PIN D15] Duration: 10 seconds
     ```

## Pin D15 Hardware Integration

### Typical Pin D15 Uses:

1. **Relay Control** - Trigger external circuits
   ```
   ESP32 Pin D15 (3.3V) → Relay Module → 12V/24V Device
   ```

2. **LED Indicator**
   ```
   ESP32 Pin D15 → 330Ω Resistor → LED (+ to VCC) → Ground
   ```

3. **Solenoid/Lock Control**
   ```
   ESP32 Pin D15 → MOSFET → Solenoid → Power Supply
   ```

### Example Circuit (Relay):

```
ESP32 D15 (GPIO 15)
      ├─── 1kΩ Resistor ──┐
                           ├──→ Relay Coil (5V)
                          │
                    GND ──┘
                    
Relay Normally Open (N.O.)
      ├─── Load Circuit (Lock, Door, etc.)
      └─── Ground
```

## Troubleshooting

### Issue: "Cannot connect to ESP32"

**Symptoms**: Django logs show connection errors

**Solutions**:
1. Check ESP32 IP address is correct
   ```bash
   # Check ESP32 serial output for "IP Address: xxx.xxx.xxx.xxx"
   ```

2. Verify ESP32 is connected to same WiFi network
   ```bash
   # Check WiFi SSID and password in ESP32 code
   ```

3. Check firewall not blocking port 80
   ```bash
   # Try pinging ESP32
   ping 192.168.137.193
   ```

4. Update Django settings with correct IP:
   ```python
   ESP32_PIN_D15_IP = 'your.esp32.ip.address'
   ```

### Issue: Pin doesn't activate

**Symptoms**: No errors, but pin stays LOW

**Solutions**:
1. Verify GPIO 15 is correctly configured in Arduino code
   ```cpp
   const int PIN_D15 = 15;
   pinMode(PIN_D15, OUTPUT);
   digitalWrite(PIN_D15, LOW);  // Initialize to LOW
   ```

2. Check pin isn't already in use by camera or other peripherals

3. Test directly with curl:
   ```bash
   curl -X POST http://192.168.137.193:80/activate-pin-d15
   ```

4. Monitor ESP32 serial output for activation logs

### Issue: Face authentication not triggering pin

**Symptoms**: Authentication succeeds but pin doesn't activate

**Solutions**:
1. Check browser console for JavaScript errors
   - Open DevTools (F12)
   - Check Console tab for error messages

2. Verify CSRF token is being sent
   - Check Network tab in DevTools
   - Verify `X-CSRFToken` header is present

3. Check Django logs for `activate_pin_d15` errors
   ```bash
   # Watch Django console for errors
   tail -f <console_output>
   ```

## API Response Codes

### Success (200)
```json
{
  "status": "success",
  "message": "Pin D15 activated for 10 seconds",
  "esp32_response": {...}
}
```

### ESP32 Error (400)
```json
{
  "status": "error",
  "message": "ESP32 returned status <code>",
  "esp32_status": <code>
}
```

### Timeout (408)
```json
{
  "status": "error",
  "message": "ESP32 timeout",
  "help": "Check if ESP32 IP is correct. Currently configured: <IP>"
}
```

### Connection Error (503)
```json
{
  "status": "error",
  "message": "Cannot connect to ESP32",
  "help": "Check ESP32 IP and network connectivity",
  "esp32_url": "<endpoint>"
}
```

## Timing Specifications

| Component | Timing | Notes |
|-----------|--------|-------|
| ESP32 Pin D15 | 10 seconds | Configurable via `PIN_ACTIVATION_DURATION` |
| HTTP Timeout | 5 seconds | Between Django and ESP32 |
| Face Auth | Variable | Depends on image quality and system load |

## Files Modified

1. ✅ `ESP32CCAM_LCD_code/ESP32CCAM_LCD_code.ino` - Added web server and pin control
2. ✅ `Cartracking/main/views.py` - Added `activate_pin_d15()` endpoint
3. ✅ `Cartracking/Cartracking/urls.py` - Added URL route for new endpoint
4. ✅ `Cartracking/main/templates/home.html` - Updated JavaScript for pin activation

## Future Enhancements

- [ ] Configurable pin D15 duration via API parameter
- [ ] Support for multiple pins (D16, D17, etc.)
- [ ] Activation duration from database settings
- [ ] Logging of all pin activations to database
- [ ] Dashboard widget to manually trigger pin
- [ ] Scheduling/automation rules for pin activation

## Support & Documentation

For issues or questions:
1. Check ESP32 serial output
2. Review Django server logs
3. Check browser console (F12)
4. Verify network connectivity between devices
5. Ensure correct IP addresses are configured

---

**Last Updated**: May 9, 2026
**Version**: 1.0
