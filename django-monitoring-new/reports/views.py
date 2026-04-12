import datetime as dt
from datetime import datetime, timezone as dt_timezone

from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from start_app.models import Device

from .models import AppUsageReport, BlockedAttempt


def _get_device(device_id):
    try:
        return Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return None


@api_view(['POST'])
def post_app_usage(request):
    device_id = request.data.get('device_id')
    date_raw = request.data.get('date')
    total_screen_time = request.data.get('total_screen_time', 0) or 0
    apps = request.data.get('apps', [])

    if not device_id or not date_raw:
        return Response(
            {'error': 'device_id and date required'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    parsed = parse_date(str(date_raw))
    if not parsed:
        return Response({'error': 'invalid date'}, status=status.HTTP_400_BAD_REQUEST)

    device = _get_device(device_id)
    if not device:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)

    report, _created = AppUsageReport.objects.update_or_create(
        device=device,
        date=parsed,
        defaults={
            'total_screen_time': int(total_screen_time),
            'apps_data': {'apps': apps},
        },
    )

    return Response({'status': 'ok', 'report_id': str(report.id)})


@api_view(['POST'])
def post_blocked_attempt(request):
    device_id = request.data.get('device_id')
    package_name = request.data.get('package_name')
    app_name = request.data.get('app_name', '')
    ts_ms = request.data.get('timestamp')
    reason = request.data.get('reason', 'PARENT_BLOCKED')

    if not device_id or not package_name or ts_ms is None:
        return Response(
            {'error': 'device_id, package_name, and timestamp required'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    device = _get_device(device_id)
    if not device:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)

    try:
        ts = datetime.fromtimestamp(int(ts_ms) / 1000.0, tz=dt_timezone.utc)
    except (TypeError, ValueError, OSError):
        return Response({'error': 'invalid timestamp'}, status=status.HTTP_400_BAD_REQUEST)

    BlockedAttempt.objects.create(
        device=device,
        package_name=package_name,
        app_name=app_name or package_name,
        timestamp=ts,
        reason=reason if reason in dict(BlockedAttempt.REASON_CHOICES) else 'PARENT_BLOCKED',
    )

    return Response({'status': 'ok'})


@api_view(['GET'])
def get_daily_reports(request, device_id):
    """device_id path param is the logical device UUID (same as query device_id elsewhere)."""
    days = int(request.query_params.get('days', 7))
    days = max(1, min(days, 90))

    device = _get_device(device_id)
    if not device:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)

    end = timezone.localdate()
    start = end - dt.timedelta(days=days - 1)

    reports = AppUsageReport.objects.filter(
        device=device,
        date__gte=start,
        date__lte=end,
    ).order_by('-date')

    out = []
    for r in reports:
        apps_list = []
        if isinstance(r.apps_data, dict):
            apps_list = r.apps_data.get('apps', []) or []

        sorted_apps = sorted(
            apps_list,
            key=lambda a: -(a.get('time_in_foreground') or 0),
        )
        most_used = [
            {'name': a.get('app_name') or a.get('package_name'), 'time': a.get('time_in_foreground') or 0}
            for a in sorted_apps[:10]
        ]

        blocked_attempts = BlockedAttempt.objects.filter(
            device=device,
            timestamp__date=r.date,
        ).count()

        out.append({
            'date': r.date.isoformat(),
            'total_screen_time': r.total_screen_time,
            'most_used_apps': most_used,
            'blocked_attempts': blocked_attempts,
        })

    return Response({'reports': out})


@api_view(['GET'])
def get_blocked_attempts(request, device_id):
    days = int(request.query_params.get('days', 7))
    days = max(1, min(days, 90))

    device = _get_device(device_id)
    if not device:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)

    end = timezone.now()
    start = end - dt.timedelta(days=days)

    rows = BlockedAttempt.objects.filter(
        device=device,
        timestamp__gte=start,
    ).order_by('-timestamp')

    attempts = []
    for row in rows:
        attempts.append({
            'package_name': row.package_name,
            'app_name': row.app_name,
            'timestamp': int(row.timestamp.timestamp() * 1000),
            'reason': row.reason,
        })

    return Response({'attempts': attempts})
