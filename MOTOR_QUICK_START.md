# Motor Control - Quick Start

## 3 Simple Steps

### Step 1: Upload Code
1. Open Arduino IDE
2. Open `Esp32CamCode/motoresp32pins.ino`
3. Update WiFi: `TASHINGA` / `1234567890` ✓ (already set)
4. Click **Upload**
5. Open Serial Monitor (115200 baud)
6. **Note the IP address** that appears (e.g., `192.168.137.6`)

### Step 2: Update Dashboard
1. Open `Cartracking/main/templates/home.html`
2. Find: `const motorESP32IP = "192.168.137.6";`
3. Replace with your ESP32 IP from Step 1
4. Save file

### Step 3: Test
1. Run Django: `python manage.py runserver 0.0.0.0:8000`
2. Open dashboard: `http://localhost:8000`
3. Go to **Authenticate** → **Capture & Authenticate**
4. On success: ✅ Motors activate for 5 seconds automatically

---

## Hardware Pins

- **Motor Pin 1**: GPIO 12
- **Motor Pin 2**: GPIO 13
- **Duration**: 5 seconds (auto stops)

## Testing Without Motors

**Check status:**
```bash
curl http://192.168.137.6/motor/status
```

**Manual trigger:**
```bash
curl -X POST http://192.168.137.6/motor/activate
```

---

**✅ Done!** Motors now activate automatically when users authenticate.
