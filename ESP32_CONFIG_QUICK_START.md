# ESP32 GPS Tracker - Quick Start Configuration

## UPDATE THESE VALUES IN THE CODE:

### WiFi Settings
```cpp
const char* SSID = "YOUR_SSID";              // ← CHANGE: Your WiFi network name
const char* PASSWORD = "YOUR_PASSWORD";      // ← CHANGE: Your WiFi password
```

### Server Configuration
```cpp
const char* SERVER_URL = "http://192.168.x.x:8000";  // ← CHANGE: Your Django server IP:port
```

**Example:**
- Local Network: `http://192.168.1.100:8000`
- With Port Forwarding: `http://your-domain.com:8000`
- Remote Server: `http://your-server-ip:8000`

### Device Identification
```cpp
const char* DEVICE_ID = "esp32_cam_gps";     // ← CHANGE: Unique name (e.g., "vehicle_01", "device_gps_1")
const char* API_TOKEN = "";                  // ← Optional: Leave empty or set if using authentication
```

## Send Frequency
```cpp
const unsigned long SEND_INTERVAL = 5000;   // ← CHANGE: Milliseconds between updates (5000 = 5 seconds)
```

Recommendations:
- **5000ms (5 sec)**: High precision, more battery usage
- **10000ms (10 sec)**: Good balance
- **30000ms (30 sec)**: Low power mode

## Hardware Pins (Edit if different from default)
```cpp
// In setup():
gpsSerial.begin(9600, SERIAL_8N1, 16, 17);
                              ^^  ^^
                              RX  TX
```

Default:
- GPIO16 = GPS TX → ESP32 RX
- GPIO17 = GPS RX → ESP32 TX

## Installation Checklist

- [ ] Arduino IDE installed
- [ ] ESP32 board support added
- [ ] TinyGPSPlus library installed
- [ ] ArduinoJson library installed
- [ ] WiFi SSID and password updated
- [ ] Server URL updated to your Django server
- [ ] Device ID created and is unique
- [ ] GPS module connected correctly (GPIO16, GPIO17)
- [ ] ESP32 connected via USB
- [ ] Code uploaded successfully
- [ ] Serial monitor shows "WiFi Connected" and "GPS STATUS: FIXED"
- [ ] Web dashboard shows device location on map

## Testing Steps

1. **Open Serial Monitor** (115200 baud)
2. **Watch for:**
   - ✓ WiFi connection message
   - ✓ GPS satellites being acquired
   - ✓ HTTP 200 responses when sending data
3. **Open Dashboard:**
   - Go to: `http://your-server-ip:8000`
   - Look for your device on the map
   - Check that location is updating

## Common Issues

| Problem | Solution |
|---------|----------|
| WiFi won't connect | Check SSID/password, check WiFi is 2.4GHz (ESP32 may not support 5GHz) |
| GPS no fix | Wait 1-2 minutes, ensure antenna has clear sky view |
| Server unreachable | Verify Django is running, check firewall, verify IP address |
| 401 Unauthorized | Check API_TOKEN if set, or verify device exists in Django |
| Connection timeout | Check network connectivity, verify server is reachable |

## Data Sent to Server (Example)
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

Every **SEND_INTERVAL** milliseconds, this data is POSTed to:
```
http://SERVER_URL/api/report-location/
```

---

**Need Help?** Check ESP32_SETUP_GUIDE.md for detailed troubleshooting
