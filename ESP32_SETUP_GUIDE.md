# ESP32 GPS Tracker - Setup Guide

## Overview
This guide explains how to set up your ESP32 camera with GPS to send location data to your CarTracking Django web application and display it on a live map.

## Prerequisites
1. **ESP32 Development Board** (with built-in WiFi)
2. **GPS Module** (connected via UART1 - GPIO16 RX, GPIO17 TX)
3. **Arduino IDE** with ESP32 board support installed
4. **Required Libraries** (install via Arduino IDE Library Manager):
   - **TinyGPSPlus** by Mikal Hart (for GPS parsing)
   - **ArduinoJson** by Benoit Blanchon (for JSON serialization)

## Step 1: Install Arduino IDE & Dependencies

### 1.1 Install Arduino IDE
Download from: https://www.arduino.cc/en/software

### 1.2 Add ESP32 Board Support
1. Open Arduino IDE
2. Go to: **File** → **Preferences**
3. In "Additional Boards Manager URLs" paste:
   ```
   https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
   ```
4. Go to: **Tools** → **Board** → **Boards Manager**
5. Search "esp32" and install "ESP32 by Espressif Systems"

### 1.3 Install Required Libraries
1. Go to: **Sketch** → **Include Library** → **Manage Libraries**
2. Search and install:
   - **TinyGPSPlus** (by Mikal Hart)
   - **ArduinoJson** (by Benoit Blanchon)

## Step 2: Configure the ESP32 Code

Open the updated `ESP32CCAM_LCD_code.ino` file and update these variables:

```cpp
// WiFi Configuration - UPDATE THESE
const char* SSID = "YOUR_SSID";              // Your WiFi network name
const char* PASSWORD = "YOUR_PASSWORD";      // Your WiFi password
const char* SERVER_URL = "http://192.168.x.x:8000";  // Your Django server
const char* DEVICE_ID = "esp32_cam_gps";     // Unique device name
const char* API_TOKEN = "";                  // Optional (leave empty if not using)
```

### Example Configuration:
```cpp
const char* SSID = "MyHomeWiFi";
const char* PASSWORD = "MyPassword123";
const char* SERVER_URL = "http://192.168.1.100:8000";
const char* DEVICE_ID = "vehicle_01";
```

## Step 3: Hardware Setup

### GPS Module Connections (using UART1):
```
GPS Module    →    ESP32
GND           →    GND
5V            →    5V (if module supports 5V) or 3.3V
TX            →    GPIO16 (RX)
RX            →    GPIO17 (TX)
```

**Note:** The code uses UART1 (GPIO16=RX, GPIO17=TX). Adjust if you're using different pins.

## Step 4: Upload Code to ESP32

1. Connect ESP32 to your computer via USB
2. In Arduino IDE:
   - Go to: **Tools** → **Board** → Select **ESP32 Dev Module**
   - Go to: **Tools** → **Port** → Select your COM port
3. Click **Upload** (or Ctrl+U)
4. Monitor serial output at **115200 baud** to verify:
   - WiFi connection
   - GPS satellite acquisition
   - Data being sent to server

## Step 5: Configure Django Backend

The Django backend is already configured to receive data. Just ensure your server is running:

```bash
cd Cartracking
python manage.py runserver 0.0.0.0:8000
```

The API endpoint `/api/report-location/` accepts POST requests with this JSON:
```json
{
  "device_id": "esp32_cam_gps",
  "lat": -17.825166,
  "lng": 31.033510,
  "speed": 45.5,
  "altitude": 1500.0,
  "accuracy": 5.0
}
```

## Step 6: Verify Data Flow

### Check Serial Monitor (Arduino IDE)
You should see output like:
```
=================================
         GPS INFORMATION
=================================
Latitude:        -17.825166
Longitude:       31.033510
Altitude (m):    1500.00
Course (deg):    120.5
Speed (km/h):    45.5
WiFi Status:     Connected ✓
GPS STATUS: FIXED ✓
=================================

[SENDING] POST to: http://192.168.1.100:8000/api/report-location/
[PAYLOAD] {"device_id":"esp32_cam_gps","lat":-17.825166,"lng":31.033510,...}
[RESPONSE] HTTP Code: 200
[SUCCESS] {"status":"ok","device":"esp32_cam_gps"}
```

### Check Django Server Console
You should see:
```
============================================================
[RECEIVED DATA] Full payload: {"device_id": "esp32_cam_gps", "lat": -17.825166, ...}
============================================================

[LOCATION DATA]
  Device ID: esp32_cam_gps
  Latitude:  -17.825166
  Longitude: 31.033510
  Speed:     45.5 km/h
[END LOCATION DATA]

✓ Location saved: ID=1, Device=esp32_cam_gps, Lat=-17.825166, Lng=31.033510
✓ Total locations for esp32_cam_gps: 1
✓ Data saved successfully for esp32_cam_gps
```

### Check Web Dashboard
1. Open: `http://localhost:8000` (or your server IP)
2. You should see:
   - Your device marker on the live map
   - Real-time GPS location updates
   - Speed displayed in device list

## Troubleshooting

### Issue: WiFi won't connect
- Check SSID and password spelling (case-sensitive)
- Verify ESP32 is in range of WiFi router
- Restart ESP32 and check serial output

### Issue: GPS not getting fix
- Ensure GPS module is powered correctly
- Check GPS connections to GPIO16 (RX) and GPIO17 (TX)
- GPS may need 30-60 seconds to acquire initial fix
- Point antenna toward sky

### Issue: Data not reaching Django server
- Verify `SERVER_URL` matches your Django server IP and port
- Check Django server is running: `python manage.py runserver 0.0.0.0:8000`
- Verify ESP32 and server are on the same network
- Check Django console for error messages

### Issue: 401 Unauthorized
- If using API tokens, verify `API_TOKEN` matches Device.api_token in Django admin
- Or leave API_TOKEN empty to skip authentication

### Issue: Connection timeout
- Check if firewall is blocking port 8000
- Verify Django server is accessible: `curl http://SERVER_IP:8000/api/devices/`

## Customization

### Change Update Frequency
```cpp
const unsigned long SEND_INTERVAL = 5000;   // Change 5000 to desired milliseconds
```

### Change GPS UART Pins
```cpp
// In setup():
gpsSerial.begin(9600, SERIAL_8N1, RX_PIN, TX_PIN);  // Change RX_PIN and TX_PIN
```

## Features Implemented

✅ Real-time GPS tracking
✅ Automatic WiFi reconnection
✅ JSON-formatted data transmission
✅ Speed, altitude, and location reporting
✅ Error logging and status display
✅ Automatic marker placement on web map
✅ Multi-device support (create multiple ESP32s with different DEVICE_IDs)

## Next Steps

1. **Multiple Devices**: Upload the same code to other ESP32s with different `DEVICE_ID` values
2. **Alert System**: The Django backend automatically detects speed violations and stationary vehicles
3. **Historical Data**: View location history in Django admin panel
4. **Camera Integration**: The ESP32 camera code can be merged with this GPS code for photo + location tracking

## Support

For issues, check:
- Serial monitor for detailed error messages
- Django server console for API errors
- Ensure all libraries are latest versions
- Restart both ESP32 and Django server

---
Last Updated: 2026-05-07
