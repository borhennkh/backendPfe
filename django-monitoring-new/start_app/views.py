from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .models import Device
from .serializers import DeviceSerializer

@api_view(['POST'])
def register_device(request):
    """Child app calls this after pairing to register device"""
    device_id = request.data.get('device_id')
    parent_id = request.data.get('parent_id')
    child_name = request.data.get('child_name', '')
    device_model = request.data.get('device_model', '')

    if not device_id or not parent_id:
        return Response({'error': 'device_id and parent_id required'}, status=status.HTTP_400_BAD_REQUEST)

    device, created = Device.objects.update_or_create(
        device_id=device_id,
        defaults={
            'parent_id': parent_id,
            'child_name': child_name or None,
            'device_model': device_model or '',
            'is_active': True,
            'is_online': True,
        },
    )

    return Response({
        'status': 'ok',
        'device_id': device.device_id,
        'created': created
    })


@api_view(['POST'])
def update_device_status(request):
    """Child app heartbeat / online status.

    The device also pushes its current enforcement-capability flags here
    (usage access, accessibility, battery). Any of these absent from the
    request is left untouched on the row (so old device builds still work).
    """
    device_id = request.data.get('device_id')
    is_online = request.data.get('is_online', True)

    if not device_id:
        return Response({'error': 'device_id required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)

    device.is_online = bool(is_online)
    fields = ['is_online', 'last_seen']

    for key, attr in (
        ('usage_access_granted', 'usage_access_granted'),
        ('accessibility_enabled', 'accessibility_enabled'),
        ('battery_ignored', 'battery_ignored'),
    ):
        if key in request.data:
            setattr(device, attr, bool(request.data.get(key)))
            fields.append(attr)

    device.save(update_fields=fields)
    return Response({'status': 'ok'})

@api_view(['GET'])
def get_devices(request, parent_id):
    """Parent app calls this to get all devices for a parent"""
    devices = Device.objects.filter(parent_id=parent_id, is_active=True)
    serializer = DeviceSerializer(devices, many=True)
    return Response(serializer.data)


@api_view(['GET', 'POST'])
def installed_apps(request, device_id):
    """
    GET  — parent fetches the installed app list for a child device.
    POST — child pushes its current list of installed apps.
    """
    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'POST':
        apps = request.data.get('apps', [])
        if not isinstance(apps, list):
            return Response({'error': 'apps must be a list'}, status=status.HTTP_400_BAD_REQUEST)
        device.installed_apps = apps
        device.save(update_fields=['installed_apps'])
        return Response({'status': 'ok', 'count': len(apps)})

    return Response({'apps': device.installed_apps})