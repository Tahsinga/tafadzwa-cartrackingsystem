from django.shortcuts import render
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponseBadRequest, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
import json
from datetime import datetime
import sys
import math

from .models import Device, Location, Alert


def home(request):
    # include devices so the homepage shows current device info
    devices = Device.objects.all()
    locations = Location.objects.all()[:100]  # Get latest 100 location records
    return render(request, 'home.html', {'devices': devices, 'locations': locations})


@csrf_exempt
def report_location(request):
    """Accept POST JSON: { device_id, api_token?, lat, lng, accuracy? }
    Minimal prototype: device authenticated by api_token if present on Device.
    """
    if request.method != 'POST':
        return HttpResponseBadRequest('POST required')

    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception as e:
        print(f"[ERROR] Invalid JSON received: {e}", file=sys.stderr)
        return HttpResponseBadRequest('invalid json')

    print(f"\n{'='*60}", file=sys.stderr)
    print(f"[RECEIVED DATA] Full payload: {json.dumps(payload, indent=2)}", file=sys.stderr)
    print(f"{'='*60}\n", file=sys.stderr)

    device_id = payload.get('device_id') or payload.get('identifier')
    if not device_id:
        return HttpResponseBadRequest('device_id required')

    lat = payload.get('lat')
    lng = payload.get('lng')
    if lat is None or lng is None:
        return HttpResponseBadRequest('lat and lng required')

    try:
        lat = float(lat)
        lng = float(lng)
    except Exception:
        return HttpResponseBadRequest('lat/lng invalid')

    speed = payload.get('speed')
    if speed is not None:
        try:
            speed = float(speed)
        except Exception:
            speed = None

    print(f"[LOCATION DATA]", file=sys.stderr)
    print(f"  Device ID: {device_id}", file=sys.stderr)
    print(f"  Latitude:  {lat:.6f}", file=sys.stderr)
    print(f"  Longitude: {lng:.6f}", file=sys.stderr)
    print(f"  Speed:     {speed} km/h", file=sys.stderr)
    print(f"[END LOCATION DATA]\n", file=sys.stderr)

    api_token = payload.get('api_token') or request.headers.get('X-API-TOKEN')

    device, created = Device.objects.get_or_create(identifier=device_id, defaults={'name': device_id})
    # If device has token set, require it
    if device.api_token and device.api_token != (api_token or ''):
        return HttpResponse('unauthorized', status=401)

    # Save location
    device.update_location(lat, lng, speed)
    new_location = Location.objects.create(device=device, lat=lat, lng=lng, accuracy=payload.get('accuracy'), speed=speed)

    print(f"✓ Location saved: ID={new_location.id}, Device={device_id}, Lat={lat:.6f}, Lng={lng:.6f}", file=sys.stderr)
    print(f"✓ Total locations for {device_id}: {device.locations.count()}", file=sys.stderr)

    # Check for alerts
    check_alerts()

    print(f"✓ Data saved successfully for {device_id}\n", file=sys.stderr)

    return JsonResponse({'status': 'ok', 'device': device.identifier})


def devices_api(request):
    """Return latest devices with last location as JSON"""
    # Check for alerts
    check_alerts()
    
    devices = Device.objects.all()
    out = []
    for d in devices:
        out.append({
            'identifier': d.identifier,
            'name': d.name,
            'lat': d.lat,
            'lng': d.lng,
            'speed': d.speed or 0,
            'last_seen': d.last_seen.isoformat() if d.last_seen else None,
        })
    return JsonResponse({'devices': out})


def history_api(request):
    """Return location history for a device within date range"""
    device_id = request.GET.get('device_id', 'esp_car')
    from_date_str = request.GET.get('from')
    to_date_str = request.GET.get('to')

    try:
        device = Device.objects.get(identifier=device_id)
    except Device.DoesNotExist:
        print(f"[HISTORY API] Device not found: {device_id}", file=sys.stderr)
        return JsonResponse({'error': 'Device not found'}, status=404)

    locations = Location.objects.filter(device=device).order_by('-recorded_at')

    if from_date_str:
        try:
            from_date = datetime.fromisoformat(from_date_str.replace('Z', '+00:00'))
            locations = locations.filter(recorded_at__gte=from_date)
        except ValueError:
            pass

    if to_date_str:
        try:
            to_date = datetime.fromisoformat(to_date_str.replace('Z', '+00:00'))
            locations = locations.filter(recorded_at__lte=to_date)
        except ValueError:
            pass

    locations = locations[:1000]  # limit to 1000 for performance
    locations = list(locations)  # Convert to list and reverse to get chronological order
    locations.reverse()

    print(f"[HISTORY API] Device: {device_id} | Total locations: {len(locations)}", file=sys.stderr)

    out = []
    for loc in locations:
        out.append({
            'lat': loc.lat,
            'lng': loc.lng,
            'speed': loc.speed or 0,
            'recorded_at': loc.recorded_at.isoformat(),
        })

    return JsonResponse({'locations': out})


def calculate_distance(lat1, lon1, lat2, lon2):
    """Calculate distance between two coordinates using Haversine formula (in km)"""
    R = 6371  # Earth's radius in km
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = math.sin(delta_lat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    distance = R * c
    
    return distance


def distance_api(request):
    """Calculate total distance traveled for a device"""
    device_id = request.GET.get('device_id', 'ESP_GPS_001')
    
    try:
        device = Device.objects.get(identifier=device_id)
    except Device.DoesNotExist:
        return JsonResponse({'error': 'Device not found', 'device_id': device_id}, status=404)
    
    # Get all locations for this device, ordered chronologically
    locations = Location.objects.filter(device=device).order_by('recorded_at')
    
    total_distance = 0.0
    segments = []
    
    print(f"[DISTANCE API] Device: {device_id} | Total location records: {locations.count()}", file=sys.stderr)
    
    for i in range(1, locations.count()):
        prev_loc = locations[i-1]
        curr_loc = locations[i]
        
        dist = calculate_distance(prev_loc.lat, prev_loc.lng, curr_loc.lat, curr_loc.lng)
        
        # Filter out GPS noise (segments less than 5 meters)
        if dist > 0.005:
            total_distance += dist
            segments.append({
                'from': f"{prev_loc.lat:.5f}, {prev_loc.lng:.5f}",
                'to': f"{curr_loc.lat:.5f}, {curr_loc.lng:.5f}",
                'distance': round(dist, 4),
                'time': (curr_loc.recorded_at - prev_loc.recorded_at).total_seconds()
            })
    
    print(f"[DISTANCE API] Total: {total_distance:.2f} km | Segments: {len(segments)}", file=sys.stderr)
    
    return JsonResponse({
        'device_id': device_id,
        'total_distance_km': round(total_distance, 2),
        'total_records': locations.count(),
        'segments_with_movement': len(segments),
        'first_location': {
            'lat': locations.first().lat,
            'lng': locations.first().lng,
            'recorded_at': locations.first().recorded_at.isoformat()
        } if locations.exists() else None,
        'last_location': {
            'lat': locations.last().lat,
            'lng': locations.last().lng,
            'recorded_at': locations.last().recorded_at.isoformat()
        } if locations.exists() else None,
        'debug_segments': segments[:5]  # Show first 5 segments for debugging
    })


def device_stats_api(request):
    """Get statistics for all devices to verify data is being saved"""
    try:
        devices = Device.objects.all()
        stats = []
        
        for device in devices:
            location_count = device.locations.count()
            first_loc = device.locations.last()  # Last in reverse order is first recorded
            last_loc = device.locations.first()  # First in reverse order is last recorded
            
            stats.append({
                'device_id': device.identifier,
                'name': device.name,
                'total_locations': location_count,
                'last_location': {
                    'lat': device.lat,
                    'lng': device.lng,
                    'speed': device.speed,
                    'recorded_at': device.last_seen.isoformat() if device.last_seen else None
                } if device.lat and device.lng else None,
                'first_recorded': first_loc.recorded_at.isoformat() if first_loc else None,
                'last_recorded': last_loc.recorded_at.isoformat() if last_loc else None,
                'status': 'online' if (device.last_seen and (timezone.now() - device.last_seen).total_seconds() < 30) else 'offline'
            })
            
            print(f"[DEVICE STATS] {device.identifier}: {location_count} locations (online: {device.last_seen})", file=sys.stderr)
        
        return JsonResponse({
            'devices': stats,
            'total_devices': len(stats),
            'timestamp': timezone.now().isoformat()
        })
    except Exception as e:
        print(f"[ERROR] Device stats error: {e}", file=sys.stderr)
        return JsonResponse({'error': str(e)}, status=500)



def alerts_api(request):
    """Return unresolved alerts"""
    alerts = Alert.objects.filter(resolved=False).select_related('device')
    out = []
    for alert in alerts:
        out.append({
            'id': alert.id,
            'device': alert.device.identifier,
            'device_name': alert.device.name,
            'alert_type': alert.alert_type,
            'message': alert.message,
            'created_at': alert.created_at.isoformat(),
        })
    return JsonResponse({'alerts': out})


@csrf_exempt
def resolve_alert(request):
    if request.method != 'POST':
        return HttpResponseBadRequest('POST required')
    
    try:
        payload = json.loads(request.body.decode('utf-8'))
        alert_id = payload.get('id')
        alert = Alert.objects.get(id=alert_id)
        alert.resolved = True
        alert.save()
        return JsonResponse({'status': 'ok'})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


def check_alerts():
    """Check for new alerts and create them"""
    from django.utils import timezone
    now = timezone.now()
    
    # Stationary alert: device with speed 0 for more than 30 minutes
    thirty_min_ago = now - timezone.timedelta(minutes=30)
    stationary_devices = Device.objects.filter(
        speed=0,
        last_seen__lt=thirty_min_ago
    ).exclude(
        alerts__alert_type='stationary',
        alerts__resolved=False
    )
    for device in stationary_devices:
        Alert.objects.create(
            device=device,
            alert_type='stationary',
            message=f"Device has been stationary for more than 30 minutes at {device.lat}, {device.lng}"
        )
    
    # Offline alert: device not seen for more than 1 hour
    one_hour_ago = now - timezone.timedelta(hours=1)
    offline_devices = Device.objects.filter(
        last_seen__lt=one_hour_ago
    ).exclude(
        alerts__alert_type='offline',
        alerts__resolved=False
    )
    for device in offline_devices:
        Alert.objects.create(
            device=device,
            alert_type='offline',
            message="Device has not reported location for more than 1 hour"
        )
    
    # Speed alert: if speed > 60 km/h (example)
    high_speed_devices = Device.objects.filter(speed__gt=60)
    for device in high_speed_devices:
        # Check if recent alert exists
        recent_alert = Alert.objects.filter(
            device=device,
            alert_type='speed',
            created_at__gt=now - timezone.timedelta(minutes=5)
        ).exists()
        if not recent_alert:
            Alert.objects.create(
                device=device,
                alert_type='speed',
                message=f"Device exceeded speed limit: {device.speed} km/h"
            )


@csrf_exempt
def delete_device(request):
    """Delete a device by identifier"""
    if request.method != 'POST':
        return HttpResponseBadRequest('POST required')
    
    try:
        payload = json.loads(request.body.decode('utf-8'))
        device_id = payload.get('device_id')
        
        if not device_id:
            return HttpResponseBadRequest('device_id required')
        
        device = Device.objects.get(identifier=device_id)
        device_name = device.name
        device.delete()
        
        print(f"✓ Device deleted: {device_id} ({device_name})", file=sys.stderr)
        return JsonResponse({'status': 'ok', 'message': f'Device {device_name} deleted successfully'})
    except Device.DoesNotExist:
        return JsonResponse({'error': 'Device not found'}, status=404)
    except Exception as e:
        print(f"[ERROR] Delete device error: {e}", file=sys.stderr)
        return JsonResponse({'error': str(e)}, status=400)



