# Face Authentication + Pin D15 - Quick Start Guide

## 🚀 Quick Setup (5 minutes)

### Step 1: ESP32 Arduino Code (2 min)

1. **Update WiFi Credentials** in `ESP32CCAM_LCD_code.ino`:
   ```cpp
   const char* SSID = "TASHINGA";              // Your WiFi
   const char* PASSWORD = "1234567890";       // Your Password
   const char* SERVER_URL = "http://172.16.9.17:8000";  // Django IP
   ```

2. **Verify Pin Configuration**:
   ```cpp
   const int PIN_D15 = 15;  // GPIO 15 (change if needed)
   ```

3. **Upload to ESP32** using Arduino IDE

4. **Note the ESP32 IP Address** from serial monitor (e.g., `192.168.137.193`)

### Step 2: Django Configuration (1 min)

**Option A: Edit `settings.py`**
```python
# Add to Cartracking/settings.py
ESP32_PIN_D15_IP = '192.168.137.193'  # Your ESP32 IP from Step 1
```

**Option B: Environment Variable**
```bash
export ESP32_PIN_D15_IP=192.168.137.193
```

### Step 3: Restart Django (1 min)

```bash
cd Cartracking
python manage.py runserver 0.0.0.0:8000
```

### Step 4: Test It! (1 min)

1. Go to: `http://localhost:8000`
2. Navigate to **User Management & Face Authentication** section
3. Click the **blue user-check button** 👤✓
4. If face matches registered user:
   - ✅ Authentication succeeds
   - 🔌 **PIN D15 automatically activates for 10 seconds**

---

## 🔌 Hardware Connection

### Minimal Setup (LED Test)

```
ESP32 Pin D15 ─────────┬──────── 330Ω Resistor ──── LED ──── GND
                       │
                      GND
```

### Relay Control

```
ESP32 Pin D15 ─── 1kΩ Resistor ── Relay Coil (5V) ── GND
                                       │
                          Relay NO ─── Load ── GND
```

---

## ✅ Verification Checklist

- [ ] ESP32 shows "WiFi Connected ✓" in serial monitor
- [ ] Django server running without errors
- [ ] Browser console shows no JavaScript errors (F12)
- [ ] Direct test works:
  ```bash
  curl -X POST http://192.168.137.193:80/activate-pin-d15
  ```
  Returns: `{"status":"success","message":"Pin D15 activated for 10 seconds"...}`

---

## 🔍 Test Face Authentication

### Register a Test User First:

1. Dashboard → **User Management & Face Authentication**
2. Click **📸 Capture Face** button
3. Enter name (e.g., "Test User")
4. Click **Register** button
5. Your face is now registered!

### Authenticate with Face:

1. Click **📸 Capture & Authenticate** button
2. Stand in front of camera
3. Wait for result...
4. If **✅ Authentication Successful**:
   - You'll see: "🔌 PIN D15 Activated for 10 seconds"
   - GPIO 15 goes HIGH for 10 seconds
   - Then automatically goes LOW

---

## 📊 What Happens When You Click the Button

```
Step 1: Camera captures face image
          ↓
Step 2: Django /api/user/authenticate/ analyzes face
          ↓
Step 3: IF match found with registered user:
          ├─→ Call /api/activate-pin-d15/
          │      ↓
          │   Django sends POST to ESP32
          │      ↓
          │   ESP32 GPIO 15 → HIGH
          │      ↓
          │   Wait 10 seconds
          │      ↓
          │   ESP32 GPIO 15 → LOW
          │
          └─→ Show ✅ Success Message
```

---

## 🐛 Quick Troubleshooting

| Problem | Solution |
|---------|----------|
| "Cannot connect to ESP32" | Check ESP32 IP in settings, verify WiFi |
| "No face detected" | Better lighting, face must be visible in camera |
| "Authentication failed" | Register face first, ensure good lighting |
| Pin doesn't activate | Check ESP32 pin D15 not in use, verify wiring |
| Django won't start | Check `ESP32_PIN_D15_IP` environment variable |

---

## 📝 Modified Files Reference

```
✅ ESP32CCAM_LCD_code.ino          - Added WebServer + Pin D15 control
✅ Cartracking/main/views.py        - Added activate_pin_d15() endpoint
✅ Cartracking/Cartracking/urls.py - Added /api/activate-pin-d15/ route
✅ templates/home.html              - Updated to trigger pin on auth
```

---

## 📚 Full Documentation

See `FACE_AUTH_PIN_D15_INTEGRATION.md` for:
- Detailed architecture
- Advanced troubleshooting
- Hardware schematics
- API response codes
- Future enhancements

---

## 🎯 Next Steps

1. ✅ Complete Quick Start above
2. ✅ Test face authentication works
3. ✅ Verify PIN D15 activates
4. 📌 Connect your actual relay/solenoid/lock
5. 📌 Adjust PIN_ACTIVATION_DURATION if needed (default: 10 seconds)

---

**You're all set! 🚀**

