Agent prototype (IP-based) for posting laptop location to Django server

Overview
- This is a simple prototype agent that obtains an IP-based geolocation (via ipapi.co)
  and posts it to the Django endpoint `/api/report-location/`.
- Accuracy is low compared to OS location APIs or browser-assisted Wi-Fi geolocation.

Quick start (Windows)
1. Install Python if not present (3.8+).
2. Create a virtualenv and install dependencies:
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt

3. Run the Django server (on the laptop or a publicly reachable server):
   python manage.py runserver

4. Run the agent (replace server URL and device id):
   python tools\agent\tracker.py --server http://127.0.0.1:8000/api/report-location/ --device-id my-laptop-1

Scheduling as background task (Windows)
- Use Task Scheduler to run the above command at logon. Configure the task to run whether user is logged in or not if desired.

Notes & next steps
- For reliable, higher-accuracy background tracking, implement an OS-specific agent using native location APIs (Windows Location API, macOS CoreLocation) or require the browser page to run with geolocation permission.
- Add secure authentication (API tokens) and HTTPS before production use.
- Respect privacy and legal constraints: always obtain explicit user consent.
