# Motor Control API Setup Guide

## ✅ Changes Made

### 1. Django Backend (`views.py`)
- **NEW**: `activate_motor()` function added
- Endpoint: `POST /api/activate-motor/`
- Reads ESP32 motor IP from `settings.ESP32_MOTOR_IP`
- Sends request to: `http://{ESP32_MOTOR_IP}:80/motor/activate`
- Full error handling with timeout (3s), connection errors, JSON parsing
- Comprehensive logging to stderr for debugging

### 2. Django Settings (`settings.py`)
- **NEW**: `ESP32_MOTOR_IP = os.environ.get('ESP32_MOTOR_IP', '192.168.137.193')`
- Can be overridden by environment variable
- Default: `192.168.137.193` (adjust if your ESP32 IP is different)

### 3. URL Routing (`urls.py`)
- **NEW**: `path('api/activate-motor/', views.activate_motor, name='activate_motor')`
- Registered in urlpatterns
- Ready for POST requests

### 4. Web Dashboard (`home.html`)
- **UPDATED**: `activateMotorOnAuth()` function
- Now calls: `POST /api/activate-motor/` instead of direct ESP32 call
- Uses proper CSRF token handling
- Enhanced console logging with `[MOTOR]` prefix
- Shows visual feedback to user

---

## 🔧 Configuration

### Option 1: Modify Default IP in code
Edit [settings.py](Cartracking/Cartracking/settings.py#L131):
```python
ESP32_MOTOR_IP = os.environ.get('ESP32_MOTOR_IP', '192.168.137.193')  # ← Change this IP
```

### Option 2: Use Environment Variable (Recommended)
Create/update `.env` file in `CarTracking_system/` root:
```env
ESP32_MOTOR_IP=192.168.X.X
```

---

## 🚀 Testing Steps

### 1. Ensure ESP32 Motor Controller is Running
- Upload `Esp32CamCode/motoresp32pins.ino` to your ESP32
- Check serial monitor for:
  ```
  ╔════════════════════════════════════════╗
  ║   ESP32 Motor Controller Started       ║
  ║   IP: 192.168.X.X                      ║
  ║   Ready for commands on port 80        ║
  ╚════════════════════════════════════════╝
  ```

### 2. Start Django Server
```bash
cd Cartracking
python manage.py runserver
```

### 3. Direct API Test (using curl or Postman)
```bash
curl -X POST http://localhost:8000/api/activate-motor/
```

Expected Response (Success):
```json
{
  "status": "success",
  "message": "Motors activated for 5 seconds",
  "esp32_response": {
    "status": "MOTOR_ACTIVATED",
    "duration": 5000,
    "pins": [12, 13]
  }
}
```

Expected Response (ESP32 Timeout):
```json
{
  "status": "error",
  "message": "ESP32 motor controller timeout",
  "help": "Check if ESP32 IP is correct. Currently configured: 192.168.137.193",
  "esp32_ip": "192.168.137.193"
}
```

### 4. Dashboard Test
1. Open dashboard at `http://localhost:8000/`
2. Authenticate with face recognition
3. Motors should activate for 5 seconds
4. Check browser console for `[MOTOR]` messages
5. Check Django console for `[MOTOR ACTIVATION]` output

### 5. ESP32 Serial Monitor
Should show during motor activation:
```
╔════════════════════════════════════════╗
║   🔴 MOTOR REQUEST RECEIVED            ║
║   Client IP: 192.168.X.X               ║
║   Action: ACTIVATING MOTORS            ║
╚════════════════════════════════════════╝

GPIO 12: HIGH ✓
GPIO 13: HIGH ✓

⏱️  Motor running: 5s remaining...
⏱️  Motor running: 4s remaining...
⏱️  Motor running: 3s remaining...
⏱️  Motor running: 2s remaining...
⏱️  Motor running: 1s remaining...

GPIO 12: LOW ✓
GPIO 13: LOW ✓
```

---

## 🐛 Debugging

### Check Django Logs
Django stderr will show `[MOTOR]` prefixed debug messages:
```
[MOTOR] Target ESP32: http://192.168.137.193:80/motor/activate
[MOTOR] Sending POST request to ESP32...
[MOTOR] Response Status: 200
[MOTOR] ✅ SUCCESS! Motors activated
```

### Check Browser Console
Open DevTools (F12) and look for:
```
╔═══════════════════════════════════════╗
║    🔴 MOTOR ACTIVATION TRIGGERED     ║
╚═══════════════════════════════════════╝
[MOTOR] Calling Django API: /api/activate-motor/
[MOTOR] Response Status: 200
[MOTOR] ✅ MOTORS ACTIVATED SUCCESSFULLY!
```

### Common Issues

| Issue | Solution |
|-------|----------|
| **408 Timeout** | ESP32 IP wrong or not powered on. Check `ESP32_MOTOR_IP` in settings.py |
| **503 Connection Error** | Network connectivity issue. Verify ESP32 and Django server on same network |
| **Motors don't activate** | Check GPIO 12 & 13 are connected correctly on ESP32 |
| **No ESP32 logs** | Verify serial monitor baud rate is 115200 |

---

## 📝 Architecture

```
Dashboard (home.html)
    ↓
POST /api/activate-motor/
    ↓
Django Backend (views.py)
    ↓
POST http://192.168.X.X:80/motor/activate
    ↓
ESP32 Motor Controller
    ↓
GPIO 12 + GPIO 13 → HIGH (5 seconds)
```

---

## ⚙️ Files Modified

- [views.py](Cartracking/main/views.py) - Added `activate_motor()` function
- [settings.py](Cartracking/Cartracking/settings.py#L131) - Added `ESP32_MOTOR_IP` config
- [urls.py](Cartracking/Cartracking/urls.py) - Added route to motor endpoint
- [home.html](Cartracking/main/templates/home.html) - Updated `activateMotorOnAuth()` function
