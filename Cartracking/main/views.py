import base64
import os
import json
import sys
import math
import requests
import re
from datetime import datetime

from django.conf import settings
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponseBadRequest, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone

import openai
from deepface import DeepFace
import cv2
import numpy as np
from PIL import Image

from .models import Device, Location, Alert, Driver, User


def home(request):
    # include devices so the homepage shows current device info
    devices = Device.objects.all()
    locations = Location.objects.all()[:100]  # Get latest 100 location records
    esp32_camera_url = getattr(settings, 'ESP32_CAMERA_URL', 'http://192.168.137.6')
    # Use the base URL directly (no /stream appended)
    return render(request, 'home.html', {
        'devices': devices,
        'locations': locations,
        'esp32_camera_url': esp32_camera_url,
    })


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


def capture_camera_frame_bytes():
    camera_url = getattr(settings, 'ESP32_CAMERA_URL', None) or os.environ.get('ESP32_CAMERA_URL')
    if not camera_url:
        raise RuntimeError('ESP32_CAMERA_URL is not configured')

    camera_url = camera_url.rstrip('/')
    camera_base = camera_url
    if camera_base.endswith('/stream'):
        camera_base = camera_base[:-len('/stream')]

    endpoints = [
        camera_url,
        camera_base + '/capture',
        camera_base + '/jpg',
        camera_base + '/jpeg',
        camera_base + '/snapshot',
        camera_base + '/stream',
    ]

    for endpoint in endpoints:
        try:
            resp = requests.get(endpoint, stream=True, timeout=10)
            if not resp.ok:
                continue
            content_type = resp.headers.get('Content-Type', '')
            data = b''
            if 'multipart' in content_type.lower() or 'mjpeg' in content_type.lower():
                for chunk in resp.iter_content(chunk_size=1024):
                    if not chunk:
                        continue
                    data += chunk
                    start = data.find(b'\xff\xd8')
                    end = data.find(b'\xff\xd9', start + 2) if start != -1 else -1
                    if start != -1 and end != -1:
                        return data[start:end + 2]
                continue
            else:
                data = resp.content
                if data.startswith(b'\xff\xd8') and data.endswith(b'\xff\xd9'):
                    return data
        except Exception:
            continue

    raise RuntimeError('Unable to capture image from ESP32 camera. Check ESP32_CAMERA_URL and network access.')


def drivers_api(request):
    """Return all driver records and their assigned devices."""
    drivers = Driver.objects.select_related('device').all()
    out = []
    for driver in drivers:
        out.append({
            'id': driver.id,
            'name': driver.name,
            'device_identifier': driver.device.identifier if driver.device else None,
            'device_name': driver.device.name if driver.device else None,
            'image_url': request.build_absolute_uri(driver.image.url) if driver.image else None,
        })
    return JsonResponse({'drivers': out})


@csrf_exempt
def save_driver(request):
    if request.method != 'POST':
        return HttpResponseBadRequest('POST required')

    name = request.POST.get('name')
    device_identifier = request.POST.get('device_identifier')
    driver_id = request.POST.get('driver_id')
    image = request.FILES.get('image')

    if not name:
        return HttpResponseBadRequest('name required')

    driver = None
    if driver_id:
        try:
            driver = Driver.objects.get(id=driver_id)
        except Driver.DoesNotExist:
            return JsonResponse({'error': 'Driver not found'}, status=404)

    if not driver:
        driver = Driver(name=name)
    else:
        driver.name = name

    if image:
        driver.image = image

    if device_identifier:
        try:
            device = Device.objects.get(identifier=device_identifier)
            existing_driver = Driver.objects.filter(device=device).exclude(id=driver.id).first()
            if existing_driver:
                existing_driver.device = None
                existing_driver.save()
            driver.device = device
        except Device.DoesNotExist:
            return JsonResponse({'error': 'Device not found'}, status=404)
    else:
        driver.device = None

    driver.save()

    return JsonResponse({'status': 'ok', 'driver_id': driver.id})


@csrf_exempt
def authenticate_driver(request):
    if request.method != 'POST':
        return HttpResponseBadRequest('POST required')

    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception as e:
        print(f"[ERROR] Invalid JSON received: {e}", file=sys.stderr)
        return HttpResponseBadRequest('invalid json')

    driver_id = payload.get('driver_id')
    captured_image = payload.get('captured_image')

    if not driver_id:
        return HttpResponseBadRequest('driver_id required')

    try:
        driver = Driver.objects.select_related('device').get(id=driver_id)
    except Driver.DoesNotExist:
        return JsonResponse({'error': 'Driver not found'}, status=404)

    if not driver.image:
        return JsonResponse({'error': 'Driver does not have a reference image'}, status=400)

    if not captured_image:
        try:
            frame_bytes = capture_camera_frame_bytes()
            captured_image = f"data:image/jpeg;base64,{base64.b64encode(frame_bytes).decode('utf-8')}"
        except Exception as exc:
            return JsonResponse({'error': 'Unable to capture image from camera', 'details': str(exc)}, status=500)
    elif not captured_image.startswith('data:image/'):
        captured_image = f"data:image/jpeg;base64,{captured_image}"

    openai_api_key = settings.OPENAI_API_KEY
    if not openai_api_key or openai_api_key == 'your-openai-api-key-here':
        return JsonResponse({'error': 'OPENAI_API_KEY is not configured. Please set it in settings.py or as an environment variable.'}, status=500)

    openai_client = openai.OpenAI(api_key=openai_api_key)
    driver_image_url = request.build_absolute_uri(driver.image.url)
    prompt_text = (
        "Compare the driver reference image with the captured passenger image. "
        "If they are the same person, answer PASS. If they are not the same person, answer FAIL. "
        "Only return PASS or FAIL."
    )

    try:
        response = openai_client.responses.create(
            model='gpt-4.1-mini',
            input=[
                {
                    'role': 'user',
                    'content': [
                        {'type': 'input_text', 'text': prompt_text},
                        {'type': 'input_image', 'image_url': driver_image_url, 'detail': 'auto'},
                        {'type': 'input_image', 'image_url': captured_image, 'detail': 'auto'},
                    ],
                }
            ],
            max_output_tokens=20,
        )
        answer = response.output_text.strip().upper()
        print(f"[OPENAI AUTH] driver={driver.id}, answer={answer}", file=sys.stderr)
    except Exception as exc:
        print(f"[ERROR] OpenAI auth failure: {exc}", file=sys.stderr)
        return JsonResponse({'error': 'OpenAI request failed', 'details': str(exc)}, status=500)

    if 'PASS' in answer and 'FAIL' not in answer:
        result = 'pass'
        message = 'Authentication passed.'
    elif 'FAIL' in answer:
        result = 'fail'
        message = 'Authentication failed.'
    else:
        result = 'unknown'
        message = f'Unable to determine authentication result: {answer}'

    return JsonResponse({'status': 'ok', 'result': result, 'message': message})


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


def users_api(request):
    """Return all users for face authentication"""
    users = User.objects.all()
    out = []
    for user in users:
        out.append({
            'id': user.id,
            'name': user.name,
            'face_image_url': request.build_absolute_uri(user.face_image.url) if user.face_image else None,
            'is_active': user.is_active,
            'created_at': user.created_at.isoformat(),
        })
    return JsonResponse({'users': out})


@csrf_exempt
def register_user(request):
    """Register a new user with face image"""
    if request.method != 'POST':
        return HttpResponseBadRequest('POST required')

    name = request.POST.get('name')
    face_image = request.FILES.get('face_image')

    if not name or not face_image:
        return HttpResponseBadRequest('name and face_image required')

    # Check if user already exists
    if User.objects.filter(name=name).exists():
        return JsonResponse({'error': 'User with this name already exists'}, status=400)

    user = User(name=name, face_image=face_image)
    user.save()
    print(f"[DEBUG] User {name} registered with face image: {user.face_image.name}", file=sys.stderr)
    print(f"[DEBUG] Image path: {os.path.join(settings.MEDIA_ROOT, user.face_image.name)}", file=sys.stderr)

    # Generate face embedding using DeepFace
    try:
        image_path = os.path.join(settings.MEDIA_ROOT, user.face_image.name)

        # Use DeepFace to extract face embedding
        embedding = DeepFace.represent(
            img_path=image_path,
            model_name="Facenet",
            detector_backend="mtcnn",
            enforce_detection=True
        )

        if embedding:
            # Store the embedding as JSON
            user.face_embedding = {'embedding': embedding[0]['embedding']}
            user.save()
            print(f"[DEBUG] Face embedding generated for user {name}", file=sys.stderr)
        else:
            print(f"[WARNING] No face detected in image for user {name}", file=sys.stderr)
            return JsonResponse({'error': 'No face detected in the uploaded image. Please upload a clear face photo.'}, status=400)

    except Exception as e:
        print(f"[WARNING] Failed to generate face embedding: {e}", file=sys.stderr)
        # Don't fail registration, just warn
        pass

    return JsonResponse({'status': 'ok', 'user_id': user.id})


@csrf_exempt
def authenticate_user(request):
    """Authenticate user using face image"""
    if request.method != 'POST':
        return HttpResponseBadRequest('POST required')

    face_image = request.FILES.get('face_image')
    if not face_image:
        return HttpResponseBadRequest('face_image required')

    # Save temp image (use cross-platform temp directory)
    import tempfile
    temp_fd, temp_image_path = tempfile.mkstemp(suffix='.jpg')
    try:
        with os.fdopen(temp_fd, 'wb') as f:
            for chunk in face_image.chunks():
                f.write(chunk)
    except Exception as e:
        return JsonResponse({'error': f'Failed to save temporary image: {str(e)}'}, status=500)

    try:
        users = User.objects.filter(face_image__isnull=False, is_active=True).exclude(face_embedding__isnull=True)
        print(f"[DEBUG] Found {users.count()} registered users with face embeddings", file=sys.stderr)
        if not users:
            return JsonResponse({'result': 'fail', 'message': 'No registered users found with valid face data'})

        # Extract face embedding from the captured image
        try:
            captured_embedding = DeepFace.represent(
                img_path=temp_image_path,
                model_name="Facenet",
                detector_backend="mtcnn",
                enforce_detection=True
            )

            if not captured_embedding:
                return JsonResponse({'result': 'fail', 'message': 'No face detected in the captured image'})

            captured_vector = np.array(captured_embedding[0]['embedding'])
            print(f"[DEBUG] Captured face embedding extracted successfully", file=sys.stderr)

        except Exception as e:
            print(f"[ERROR] Failed to extract face embedding from captured image: {e}", file=sys.stderr)
            return JsonResponse({'result': 'fail', 'message': 'Could not detect a face in the captured image. Please try again with better lighting and positioning.'})

        # Compare with each registered user
        best_match = None
        best_distance = float('inf')
        best_similarity = 0

        for user in users:
            try:
                stored_embedding = user.face_embedding.get('embedding')
                if not stored_embedding:
                    continue

                stored_vector = np.array(stored_embedding)

                # Calculate cosine similarity
                similarity = np.dot(captured_vector, stored_vector) / (np.linalg.norm(captured_vector) * np.linalg.norm(stored_vector))
                distance = 1 - similarity  # Convert to distance (lower is better)

                print(f"[DEBUG] User {user.name}: similarity = {similarity:.4f}, distance = {distance:.4f}", file=sys.stderr)

                if distance < best_distance:
                    best_distance = distance
                    best_similarity = similarity
                    best_match = user

            except Exception as e:
                print(f"[ERROR] Face comparison failed for user {user.name}: {e}", file=sys.stderr)
                continue

        # Clean up temp file
        try:
            os.remove(temp_image_path)
        except:
            pass

        if best_match:
            similarity_percentage = best_similarity * 100

            if best_distance < 0.3:  # Very close match (cosine distance < 0.3)
                result = 'pass'
                message = f'Authenticated as {best_match.name}'
            elif best_distance < 0.5:  # Moderate match
                result = 'uncertain'
                message = f'Uncertain match with {best_match.name} ({similarity_percentage:.1f}% similarity)'
            else:  # Poor match
                result = 'fail'
                message = f'Authentication failed. Best match: {best_match.name} ({similarity_percentage:.1f}% similarity)'
        else:
            result = 'fail'
            message = 'No registered users found'

        print(f"[RESULT] {result.upper()}: {message}", file=sys.stderr)
        return JsonResponse({
            'result': result,
            'message': message,
            'similarity': round(best_similarity * 100, 1) if best_match else 0,
            'user': best_match.name if best_match else None,
            'distance': round(best_distance, 4) if best_match else None
        })

    except Exception as e:
        # Clean up temp file in case of error
        try:
            os.remove(temp_image_path)
        except:
            pass
        print(f"[ERROR] Authentication failed: {e}", file=sys.stderr)
        return JsonResponse({'error': f'Authentication failed: {str(e)}'}, status=500)


@csrf_exempt
def delete_user(request):
    """Delete a user by ID"""
    if request.method != 'DELETE':
        return HttpResponseBadRequest('DELETE required')

    user_id = request.GET.get('id')
    if not user_id:
        return HttpResponseBadRequest('user_id required')

    try:
        user = User.objects.get(id=user_id)
        # Delete the face image file if it exists
        if user.face_image:
            try:
                os.remove(os.path.join(settings.MEDIA_ROOT, user.face_image.name))
            except:
                pass  # Ignore if file doesn't exist
        user.delete()
        print(f"[USER DELETED] User {user_id} deleted successfully", file=sys.stderr)
        return JsonResponse({'status': 'ok', 'message': f'User {user.name} deleted successfully'})
    except User.DoesNotExist:
        return JsonResponse({'error': 'User not found'}, status=404)
    except Exception as e:
        print(f"[ERROR] Failed to delete user {user_id}: {e}", file=sys.stderr)
        return JsonResponse({'error': f'Failed to delete user: {str(e)}'}, status=500)