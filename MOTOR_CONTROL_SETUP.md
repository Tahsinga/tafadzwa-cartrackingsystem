# ESP32 Motor Control - On Authentication

## Overview
When a user successfully authenticates via facial recognition on the web dashboard, the system automatically activates 2 GPIO pins on an ESP32 for **5 seconds**, then stops.

## How It Works

### Flow Diagram
```
User Face Capture
        ↓
Django API (/api/user/authenticate/)
        ↓
Face Recognition Check
        ↓
Authentication Success (Pass)
        ↓
JavaScript: activateMotorOnAuth()
        ↓
HTTP POST to ESP32 /motor/activate
        ↓
ESP32 Sets GPIO Pins HIGH for 5 seconds
        ↓
Auto stops after 5 seconds
```

## Setup Instructions

### Step 1: Upload Motor Control Code to ESP32

1. Open Arduino IDE
2. Open: `Esp32CamCode/motoresp32pins.ino`
3. **IMPORTANT:** Update WiFi credentials at the top:
   ```cpp
   const char* SSID = "TASHINGA";      // Your WiFi SSID
   const char* PASSWORD = "1234567890"; // Your WiFi password
   ```
4. **Optional:** Change motor pins (default: GPIO 12 and GPIO 13):
   ```cpp
   const int MOTOR_PIN_1 = 12;  // First motor pin
   const int MOTOR_PIN_2 = 13;  // Second motor pin
   ```
5. Select **Board → ESP32 Dev Module**
6. Select your **COM Port**
7. Click **Upload**

### Step 2: Note ESP32 IP Address

1. Open Serial Monitor (115200 baud)
2. Watch for output like:
   ```
   ✓ WiFi Connected!
   IP Address: 192.168.137.6
   ✓ Web Server Started!
   ```
3. **Copy this IP address** - you'll need it next

### Step 3: Update home.html with ESP32 IP

1. Open: `Cartracking/main/templates/home.html`
2. Find this line (search for "motorESP32IP"):
   ```javascript
   const motorESP32IP = "192.168.137.6";  // ← UPDATE THIS
   ```
3. Replace `192.168.137.6` with your actual ESP32 IP address from Step 2
4. Save the file

### Step 4: Test It

1. Ensure Django server is running:
   ```bash
   python manage.py runserver 0.0.0.0:8000
   ```

2. Open web dashboard: `http://localhost:8000`

3. Go to the **Authenticate** section

4. Click **"📸 Capture & Authenticate"**

5. When authentication is successful:
   - ✅ Success message appears
   - 🔌 Motors activate for 5 seconds
   - Motors automatically stop

## Hardware Connection

### Wiring Example
Connect your motor driver to ESP32:

```
ESP32 GPIO 12 ──→ Motor Driver Input 1
ESP32 GPIO 13 ──→ Motor Driver Input 2
ESP32 GND      ──→ Motor Driver GND
```

**Or connect directly to motors** (if using LOW power motors):
```
GPIO 12 ──→ Motor 1
GPIO 13 ──→ Motor 2
GND     ──→ Motor GND
```

## Configuration

### Change Motor Duration
Edit `motoresp32pins.ino`:
```cpp
const int MOTOR_DURATION = 5000;  // 5000ms = 5 seconds
// Change to: 3000 for 3 seconds, 10000 for 10 seconds, etc.
```

### Change Motor Pins
Edit `motoresp32pins.ino`:
```cpp
const int MOTOR_PIN_1 = 12;  // Change pin numbers
const int MOTOR_PIN_2 = 13;
```

### Change Motor Activation Trigger
Currently triggers on successful face recognition. To disable, comment out in `home.html`:
```javascript
// activateMotorOnAuth();  // Comment this line to disable motor trigger
```

## Serial Monitor Output

When authentication triggers motors, you'll see:
```
[HTTP] Motor activation request received
[MOTOR] Activating motors for 5 seconds...
[MOTOR] Motor pins set to HIGH
... (5 seconds later) ...
[MOTOR] Deactivating motors...
[MOTOR] Motor pins set to LOW
```

## Testing Without Motors

### Check Motor Status Endpoint
Open browser or terminal:
```bash
curl http://192.168.137.6/motor/status
```

Response:
```json
{
  "status": "inactive",
  "pin1": 12,
  "pin2": 13,
  "duration": 5000
}
```

### Manual Motor Activation
```bash
curl -X POST http://192.168.137.6/motor/activate
```

Response:
```json
{
  "status": "Motor activated for 5 seconds",
  "pin1": 12,
  "pin2": 13
}
```

## Troubleshooting

### Motors don't activate on auth
1. Check ESP32 IP in `home.html` matches actual IP
2. Verify ESP32 is on same WiFi network
3. Check browser console (F12) for errors
4. Ensure motors ESP32 is running and server is started

### Serial shows "Motor activation request" but no action
- Check GPIO pin connections
- Verify motor driver is powered
- Test motor driver independently

### "Connection refused" error
- Verify ESP32 IP address is correct
- Ping the ESP32: `ping 192.168.x.x`
- Check firewall isn't blocking port 80

### Motors don't stop after 5 seconds
- Check if `MOTOR_DURATION` is set to `5000`
- Restart ESP32
- Check serial monitor for timing messages

## Advanced: Multiple Motor Controllers

To control motors from multiple ESP32 boards:

1. Upload `motoresp32pins.ino` to each ESP32 with different IPs
2. Update `home.html` to call multiple IPs:
```javascript
async function activateMotorOnAuth() {
  const motorIPs = [
    "192.168.137.6",   // Motor ESP32 #1
    "192.168.137.7",   // Motor ESP32 #2
    "192.168.137.8"    // Motor ESP32 #3
  ];
  
  for (let ip of motorIPs) {
    await fetch(`http://${ip}/motor/activate`, { method: 'POST' })
      .catch(e => console.warn(`Motor ${ip} offline`));
  }
}
```

## API Reference

### Endpoints Available on Motor ESP32

#### POST /motor/activate
- **Description**: Activate motors for 5 seconds
- **Method**: POST
- **Response**: JSON with status
- **Example**:
  ```bash
  curl -X POST http://192.168.137.6/motor/activate
  ```

#### GET /motor/status
- **Description**: Get current motor status
- **Method**: GET
- **Response**: JSON with motor info
- **Example**:
  ```bash
  curl http://192.168.137.6/motor/status
  ```

## Files Modified

✅ `Esp32CamCode/motoresp32pins.ino` - Complete rewrite with motor control logic
✅ `Cartracking/main/templates/home.html` - Added motor activation on auth

## Next Steps

- [ ] Upload motoresp32pins.ino to ESP32
- [ ] Note the ESP32 IP address
- [ ] Update home.html with correct IP
- [ ] Test authentication trigger
- [ ] Verify motors activate for 5 seconds
- [ ] (Optional) Adjust motor pins/duration as needed

## Support

For issues, check:
- Serial Monitor for ESP32 error messages
- Browser Console (F12) for JavaScript errors
- Verify WiFi connectivity
- Check GPIO pins are not in use elsewhere
- Ensure motor driver is properly powered

---

**Last Updated**: 2026-05-07
**Status**: ✅ Ready for Testing
