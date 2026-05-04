from __future__ import annotations
import time
import argparse
import requests
import sys
import threading
import json
import math
from pathlib import Path

DEFAULT_INTERVAL = 30  # seconds


def get_ip_location():
    """Get location from a public IP geolocation provider.

    Returns either None or a tuple (lat, lng, accuracy_meters, provider_name).
    Note: IP-based providers are coarse (many kilometers of error).
    """
    # provider_name, url, extractor(lambda json -> (lat, lon))
    providers = [
        ('ipapi', 'https://ipapi.co/json/', lambda d: (d.get('latitude') or d.get('lat'), d.get('longitude') or d.get('lon'))),
        ('ipwho', 'https://ipwho.is/', lambda d: (d.get('latitude'), d.get('longitude'))),
        ('ipinfo', 'https://ipinfo.io/json', lambda d: (None if not d.get('loc') else tuple(d.get('loc').split(',')))),
        ('geodb', 'https://geolocation-db.com/json/', lambda d: (d.get('latitude'), d.get('longitude'))),
        ('geoplugin', 'http://www.geoplugin.net/json.gp', lambda d: (d.get('geoplugin_latitude'), d.get('geoplugin_longitude'))),
    ]

    for name, url, extractor in providers:
        try:
            r = requests.get(url, timeout=8)
        except Exception as e:
            print(f'❌ IP location request to {name} ({url}) failed: {e}')
            continue

        if r.status_code != 200:
            # Show provider name and status to help triage rate limits (429)
            print(f'⚠️ IP provider {name} ({url}) returned status {r.status_code}')
            continue

        try:
            data = r.json()
            latlon = extractor(data)
            if not latlon:
                continue

            # Some extractors may return strings or tuples
            try:
                lat, lon = latlon
            except Exception:
                continue

            if not lat or not lon:
                continue

            # IP-based providers are coarse — estimate accuracy accordingly
            accuracy_est = 20000.0
            return float(lat), float(lon), accuracy_est, name
        except Exception as e:
            print(f'⚠️ Parsing provider {name} ({url}) failed: {e}')
            continue
    return None


def post_location(server, device_id, api_token, lat, lng, accuracy=None):
    payload = {
        'device_id': device_id,
        'lat': lat,
        'lng': lng,
        'accuracy': accuracy,
        'api_token': api_token,
    }
    try:
        r = requests.post(server, json=payload, timeout=8)
        print(f'✅ Posted to {server} ({r.status_code}): {r.text.strip()}')
        # Also write a small JSON file into the Django app static folder so the
        # frontend can optionally display this client-only location without
        # persisting it in the server database. This is intentionally a local
        # dev helper; in production you'd use a proper ephemeral endpoint or
        # websocket.
        try:
            # calculate the path to Cartracking/main/static/shared_devices.json
            base = Path(__file__).resolve().parents[2]  # Cartracking/
            static_dir = base / 'main' / 'static'
            static_dir.mkdir(parents=True, exist_ok=True)
            shared_file = static_dir / 'shared_devices.json'
            # load existing if present
            data = {}
            if shared_file.exists():
                try:
                    with shared_file.open('r', encoding='utf-8') as fh:
                        data = json.load(fh) or {}
                except Exception:
                    data = {}
            # write/update this device entry
            data[device_id] = {
                'lat': float(lat),
                'lng': float(lng),
                'accuracy': accuracy,
                'ts': int(time.time())
            }
            # atomic write
            tmp = shared_file.with_suffix('.tmp')
            with tmp.open('w', encoding='utf-8') as fh:
                json.dump(data, fh)
            tmp.replace(shared_file)
        except Exception as e:
            # non-fatal - just log and continue
            print(f'⚠️ Could not write shared_devices.json: {e}')
        return r.status_code == 200
    except Exception as e:
        print(f'❌ Post error: {e}')
        return False


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance between two points in meters."""
    # Earth radius in meters
    R = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def run_loop(server, device_id, api_token, interval, offset_lat: float = 0.012834, offset_lng: float = 0.0, hold_threshold: float = 0.0):
    """Main polling loop.

    offset_lat/offset_lng: calibration offsets (degrees) to ADD to reported coords.
    hold_threshold: if >0 (meters), small jitter below this distance will NOT be posted
                    which keeps the last posted coordinates fixed for stabilization.
    """
    print(f"🚀 Tracker started for '{device_id}' → reporting every {interval}s to {server}")
    if offset_lat or offset_lng:
        print(f"🔧 Applying calibration offsets: lat {offset_lat:+f}, lng {offset_lng:+f}")
    if hold_threshold and hold_threshold > 0:
        print(f"🛡️ Stabilization enabled: holding movement < {hold_threshold} meters")

    last_posted = None  # tuple (lat, lng)

    while True:
        loc = get_ip_location()
        if loc:
            # get_ip_location now returns (lat, lng, acc, provider)
            try:
                lat, lng, acc, provider = loc
            except Exception:
                # fallback for older return shapes
                try:
                    lat, lng, acc = loc
                    provider = 'ip'
                except Exception:
                    print('⚠️ Unexpected location format from provider, skipping')
                    time.sleep(interval)
                    continue

            print(f"📍 Coordinates (raw): Latitude={lat:.6f}, Longitude={lng:.6f} (Accuracy ~{acc}m) — provider={provider}")
            # Apply calibration offsets (useful when IP-based providers are biased)
            try:
                adj_lat = float(lat) + float(-0.012834)
                adj_lng = float(lng) + float(-0.026983)
            except Exception:
                adj_lat = lat
                adj_lng = lng

            if adj_lat != lat or adj_lng != lng:
                print(f"📍 Coordinates (adjusted): Latitude={adj_lat:.6f}, Longitude={adj_lng:.6f}")

            # If stabilization is enabled, compare with last posted point and skip
            # posting if movement is smaller than hold_threshold.
            do_post = True
            if last_posted is not None and hold_threshold and hold_threshold > 0:
                dist = haversine_meters(last_posted[0], last_posted[1], float(adj_lat), float(adj_lng))
                if dist < hold_threshold:
                    print(f"🔒 Movement {dist:.1f}m < threshold {hold_threshold}m — not posting (keeping last position)")
                    do_post = False

            if do_post:
                success = post_location(server, device_id, api_token, adj_lat, adj_lng, acc)
                if success:
                    try:
                        last_posted = (float(adj_lat), float(adj_lng))
                    except Exception:
                        last_posted = None
            # else: skipped posting — last_posted remains unchanged
        else:
            print("⚠️ Could not obtain IP-based location")
        time.sleep(interval)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--server', required=True, help='Server endpoint e.g. http://127.0.0.1:8000/api/report-location/')
    p.add_argument('--device-id', required=True, help='Unique device identifier')
    p.add_argument('--api-token', default='', help='Optional token if device configured with one')
    p.add_argument('--lat', type=float, help='Optional: force latitude (testing)')
    p.add_argument('--lng', type=float, help='Optional: force longitude (testing)')
    p.add_argument('--offset-lat', type=float, default=0.0, help='Optional: calibration offset to ADD to reported latitude (deg)')
    p.add_argument('--offset-lng', type=float, default=0.0, help='Optional: calibration offset to ADD to reported longitude (deg)')
    p.add_argument('--interval', type=int, default=DEFAULT_INTERVAL)
    p.add_argument('--hold-threshold', type=float, default=0.0, help='Optional: stabilization threshold in meters. If movement < threshold the tracker will not post updates (reduces jitter)')
    args = p.parse_args(argv)

    if args.lat is not None and args.lng is not None:
        print(f'📡 Forced coordinates mode: {args.lat}, {args.lng}')
        post_location(args.server, args.device_id, args.api_token, args.lat, args.lng, accuracy=0)
        return

    try:
        # Pass calibration offsets and optional stabilization threshold into the run loop
        run_loop(
            args.server,
            args.device_id,
            args.api_token,
            args.interval,
            offset_lat=args.offset_lat,
            offset_lng=args.offset_lng,
            hold_threshold=args.hold_threshold,
        )
    except KeyboardInterrupt:
        print('🛑 Tracker stopped')


if __name__ == '__main__':
    main()
