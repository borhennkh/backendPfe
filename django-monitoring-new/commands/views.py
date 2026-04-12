from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .models import Command
from .serializers import CommandSerializer
from start_app.models import Device

@api_view(['POST'])
def create_command(request):
    """Parent app calls this to block/unblock an app"""
    
    # Print received data for debugging
    print("📥 Received data:", request.data)
    
    device_id = request.data.get('device_id')
    command_type = request.data.get('type')
    package_name = request.data.get('package_name')
    app_name = request.data.get('app_name', '')
    
    print(f"📥 device_id: {device_id}, type: {command_type}, package: {package_name}")
    
    if not device_id:
        return Response({'error': 'device_id required'}, status=status.HTTP_400_BAD_REQUEST)
    
    if not command_type:
        return Response({'error': 'type required (BLOCK or UNBLOCK)'}, status=status.HTTP_400_BAD_REQUEST)
    
    if not package_name:
        return Response({'error': 'package_name required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': f'Device not found: {device_id}'}, status=status.HTTP_404_NOT_FOUND)
    
    command = Command.objects.create(
        device=device,
        type=command_type,
        package_name=package_name,
        app_name=app_name
    )
    
    print(f"✅ Command created: {command.id}")
    
    return Response({
        'status': 'ok',
        'command_id': str(command.id),
        'command': CommandSerializer(command).data
    })

@api_view(['GET'])
def get_pending_commands(request):
    """Child app calls this to get pending commands"""
    device_id = request.query_params.get('device_id')
    
    if not device_id:
        return Response({'error': 'device_id required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)
    
    pending_commands = Command.objects.filter(device=device, status='PENDING')
    serializer = CommandSerializer(pending_commands, many=True)
    
    return Response({'commands': serializer.data})

@api_view(['POST'])
def update_command_status(request):
    """Child app calls this after processing a command"""
    command_id = request.data.get('command_id')
    status_val = request.data.get('status')  # 'DONE' or 'FAILED'

    if status_val not in ('DONE', 'FAILED'):
        return Response(
            {'error': "status must be 'DONE' or 'FAILED'"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        command = Command.objects.get(id=command_id)
    except Command.DoesNotExist:
        return Response({'error': 'Command not found'}, status=status.HTTP_404_NOT_FOUND)

    command.status = status_val
    command.save(update_fields=['status'])

    return Response({'status': 'ok'})

@api_view(['GET'])
def get_blocked_apps(request):
    """Child app: current blocked packages (latest DONE BLOCK/UNBLOCK wins per package)."""
    device_id = request.query_params.get('device_id')

    if not device_id:
        return Response({'error': 'device_id required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)

    cmds = Command.objects.filter(
        device=device,
        status='DONE',
        type__in=['BLOCK', 'UNBLOCK'],
    ).order_by('created_at')

    # Last command per package determines state; track BLOCK timestamp for blocked_at.
    latest = {}
    for c in cmds:
        if c.type == 'BLOCK':
            latest[c.package_name] = ('BLOCK', c.created_at, c.app_name or c.package_name)
        else:
            latest[c.package_name] = ('UNBLOCK', c.created_at, c.app_name or c.package_name)

    blocked_apps = []
    for package_name, (typ, blocked_at, app_name) in latest.items():
        if typ != 'BLOCK':
            continue
        blocked_apps.append({
            'package_name': package_name,
            'app_name': app_name,
            'blocked_at': blocked_at.isoformat().replace('+00:00', 'Z'),
        })

    return Response({'blocked_apps': blocked_apps})