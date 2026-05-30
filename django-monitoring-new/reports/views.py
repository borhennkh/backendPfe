
import datetime as dt
from datetime import datetime, timezone as dt_timezone

from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from start_app.models import Device

from .categories import resolve_categories_bulk
from .models import AppUsageReport, BlockedAttempt

_ONE_HOUR_MS = 3_600_000


def _get_device(device_id):
    try:
        return Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return None


def _fmt_hour(h: int) -> str:
    h = max(0, min(23, int(h)))
    if h == 0:
        return '12am'
    if h < 12:
        return f'{h}am'
    if h == 12:
        return '12pm'
    return f'{h - 12}pm'


def _compute_category_totals(apps: list[dict]) -> dict[str, int]:
    """Aggregate per-app foreground ms into category buckets."""
    if not apps:
        return {}
    cat_map = resolve_categories_bulk(
        (a.get('package_name', ''), a.get('android_category'))
        for a in apps
        if a.get('package_name')
    )
    totals: dict[str, int] = {}
    for a in apps:
        pkg = a.get('package_name') or ''
        if not pkg:
            continue
        ms = int(a.get('time_in_foreground') or 0)
        if ms <= 0:
            continue
        cat = cat_map.get(pkg, 'Other')
        totals[cat] = totals.get(cat, 0) + ms
    return totals


@api_view(['POST'])
def post_app_usage(request):
    device_id = request.data.get('device_id')
    date_raw = request.data.get('date')
    total_screen_time = request.data.get('total_screen_time', 0) or 0
    apps = request.data.get('apps', []) or []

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

    hourly_breakdown = request.data.get('hourly_breakdown', [])
    category_totals = _compute_category_totals(apps if isinstance(apps, list) else [])

    # Day-bookend timestamps ("moments") are stored alongside the apps list
    # inside apps_data — JSONField, no migration needed. When the device
    # didn't provide them (older build) we leave the keys absent.
    apps_data_payload: dict = {'apps': apps}
    first_use_ts = request.data.get('first_use_ts')
    last_use_ts = request.data.get('last_use_ts')
    if first_use_ts is not None:
        try:
            apps_data_payload['first_use_ts'] = int(first_use_ts)
        except (TypeError, ValueError):
            pass
    if last_use_ts is not None:
        try:
            apps_data_payload['last_use_ts'] = int(last_use_ts)
        except (TypeError, ValueError):
            pass

    report, _created = AppUsageReport.objects.update_or_create(
        device=device,
        date=parsed,
        defaults={
            'total_screen_time': int(total_screen_time),
            'apps_data': apps_data_payload,
            'hourly_data': hourly_breakdown if isinstance(hourly_breakdown, list) else [],
            'category_totals': category_totals,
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
            [a for a in apps_list if (a.get('time_in_foreground') or 0) > 0],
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
            'category_totals': r.category_totals or {},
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

    icon_map: dict[str, str | None] = {}
    if isinstance(device.installed_apps, list):
        for entry in device.installed_apps:
            pkg  = entry.get('package_name') or entry.get('packageName')
            icon = entry.get('icon') or entry.get('iconBase64')
            if pkg and icon:
                icon_map[pkg] = icon

    attempts = []
    for row in rows:
        attempts.append({
            'package_name': row.package_name,
            'app_name':     row.app_name,
            'timestamp':    int(row.timestamp.timestamp() * 1000),
            'reason':       row.reason,
            'icon':         icon_map.get(row.package_name),
        })

    return Response({'attempts': attempts})


@api_view(['GET'])
def get_today_summary(request, device_id):
    """
    Returns a rich summary for today: hero stats, weekly bars, top apps,
    recent blocked attempts, and insights. Designed for the redesigned parent dashboard.
    """
    device = _get_device(device_id)
    if not device:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)

    today = timezone.localdate()
    yesterday = today - dt.timedelta(days=1)
    week_start = today - dt.timedelta(days=6)

    reports = AppUsageReport.objects.filter(
        device=device,
        date__gte=week_start,
        date__lte=today,
    ).order_by('date')
    reports_by_date = {r.date: r for r in reports}

    # --- Weekly data (Mon-Sun bars) ---
    weekly_data = []
    for i in range(7):
        d = week_start + dt.timedelta(days=i)
        r = reports_by_date.get(d)
        st = r.total_screen_time if r else 0
        weekly_data.append({
            'date': d.isoformat(),
            'day_label': d.strftime('%a'),
            'screen_time': st,
            'is_today': d == today,
        })

    # --- Today vs yesterday ---
    today_report = reports_by_date.get(today)
    today_screen_time = today_report.total_screen_time if today_report else 0
    yesterday_report = reports_by_date.get(yesterday)
    yesterday_screen_time = yesterday_report.total_screen_time if yesterday_report else 0

    past_values = [w['screen_time'] for w in weekly_data[:-1] if w['screen_time'] > 0]
    weekly_avg = int(sum(past_values) / len(past_values)) if past_values else 0

    # --- Usage label ---
    if today_screen_time == 0:
        usage_label = 'None'
        usage_message = 'No activity recorded today'
    elif today_screen_time < _ONE_HOUR_MS:
        usage_label = 'Low'
        usage_message = 'Very low usage today'
    elif today_screen_time < 2 * _ONE_HOUR_MS:
        usage_label = 'Normal'
        usage_message = 'Healthy screen time today'
    elif today_screen_time < 4 * _ONE_HOUR_MS:
        usage_label = 'Moderate'
        usage_message = 'Moderate screen time today'
    else:
        usage_label = 'High'
        usage_message = 'High screen time — consider a break'

    if weekly_avg > 0 and today_screen_time > 0:
        ratio = today_screen_time / weekly_avg
        if ratio < 0.7:
            usage_message = 'Usage lower than usual this week'
        elif ratio > 1.5:
            usage_message = 'Usage higher than usual this week'

    # --- Icon lookup: package_name → base64 icon ---
    icon_map: dict[str, str | None] = {}
    if isinstance(device.installed_apps, list):
        for entry in device.installed_apps:
            pkg = entry.get('package_name') or entry.get('packageName')
            icon = entry.get('icon') or entry.get('iconBase64')
            if pkg and icon:
                icon_map[pkg] = icon

    # --- Top apps today (read-only) ---
    top_apps = []
    if today_report and isinstance(today_report.apps_data, dict):
        apps_list = today_report.apps_data.get('apps', []) or []
        sorted_apps = sorted(
            [a for a in apps_list if (a.get('time_in_foreground') or 0) > 0],
            key=lambda a: -(a.get('time_in_foreground') or 0),
        )
        for a in sorted_apps[:5]:
            pkg = a.get('package_name', '')
            icon = a.get('icon') or icon_map.get(pkg)
            top_apps.append({
                'name': a.get('app_name') or pkg,
                'package_name': pkg,
                'time': a.get('time_in_foreground') or 0,
                'session_count': int(a.get('session_count') or 0),
                'longest_session_ms': int(a.get('longest_session_ms') or 0),
                'icon': icon,
            })

    # --- Category breakdown (today) ---
    category_totals = today_report.category_totals if today_report else {}
    category_totals = category_totals or {}
    ordered_cats = ['Games', 'Social', 'Communication', 'Education', 'Entertainment', 'Other']
    category_breakdown = []
    total_for_pct = max(1, today_screen_time or sum(category_totals.values()) or 1)
    for cat in ordered_cats:
        ms = int(category_totals.get(cat, 0) or 0)
        if ms <= 0:
            continue
        category_breakdown.append({
            'category': cat,
            'time_ms': ms,
            'percent': round(100 * ms / total_for_pct, 1),
        })
    top_category = category_breakdown[0]['category'] if category_breakdown else None

    yesterday_category_totals = yesterday_report.category_totals if yesterday_report else {}
    yesterday_category_totals = yesterday_category_totals or {}

    # --- Blocked attempts (scoped to last 7 days, grouped by local date) ---
    total_blocked_today = BlockedAttempt.objects.filter(
        device=device, timestamp__date=today
    ).count()
    total_blocked_all = BlockedAttempt.objects.filter(device=device).count()

    recent_window_start = today - dt.timedelta(days=6)
    recent_rows = BlockedAttempt.objects.filter(
        device=device,
        timestamp__date__gte=recent_window_start,
    ).order_by('-timestamp')[:20]
    recent_attempts = []
    for row in recent_rows:
        local_ts = row.timestamp.astimezone()
        local_date = local_ts.date()
        time_hm = local_ts.strftime('%H:%M')
        if local_date == today:
            day_header = 'Today'
            time_label = f'Today {time_hm}'
        elif local_date == yesterday:
            day_header = 'Yesterday'
            time_label = f'Yesterday {time_hm}'
        else:
            day_header = local_ts.strftime('%a %d %b')
            time_label = local_ts.strftime('%a %d %b, %H:%M')
        recent_attempts.append({
            'app_name': row.app_name,
            'package_name': row.package_name,
            'time_label': time_label,
            'time_hm': time_hm,
            'attempt_date': local_date.isoformat(),
            'day_header': day_header,
            'attempt_ts': int(row.timestamp.timestamp() * 1000),
            'icon': icon_map.get(row.package_name),
            'reason': row.reason,
        })

    # --- Hourly data + peak hour ---
    # Each device-side hourly bucket carries a `top_pkg` (most-used package
    # inside that hour). We resolve those to categories in one bulk hit so the
    # parent UI can color each bar by what dominated that hour.
    raw_hourly = []
    if today_report and isinstance(today_report.hourly_data, list):
        raw_hourly = today_report.hourly_data or []

    hourly_android_cat: dict[str, int | None] = {}
    if today_report and isinstance(today_report.apps_data, dict):
        for a in today_report.apps_data.get('apps', []) or []:
            pkg = a.get('package_name', '')
            if pkg and a.get('android_category') is not None:
                hourly_android_cat[pkg] = a.get('android_category')

    hourly_top_pkgs = [
        (b.get('top_pkg'), hourly_android_cat.get(b.get('top_pkg')))
        for b in raw_hourly
        if b.get('top_pkg')
    ]
    hourly_cat_map = resolve_categories_bulk(hourly_top_pkgs) if hourly_top_pkgs else {}

    hourly_data = []
    peak_hour = None
    peak_hour_label = ''
    for b in raw_hourly:
        out = {
            'hour': int(b.get('hour', 0)),
            'time_ms': int(b.get('time_ms') or 0),
        }
        top_pkg = b.get('top_pkg')
        if top_pkg:
            out['top_pkg'] = top_pkg
            out['top_category'] = hourly_cat_map.get(top_pkg, 'Other')
        hourly_data.append(out)
    if hourly_data:
        peak = max(hourly_data, key=lambda b: int(b.get('time_ms') or 0), default=None)
        if peak and int(peak.get('time_ms') or 0) > 0:
            peak_hour = int(peak.get('hour', 0))
            peak_hour_label = f'{_fmt_hour(peak_hour)} – {_fmt_hour(peak_hour + 1)}'

    # --- Insights (human-readable, severity-ranked) ---
    # Each insight carries a `severity` in {high, medium, low}. The parent UI
    # promotes the highest-severity one as a hero row and renders the rest as
    # a compact ranked list — so the most important signal is always first.
    insights = []
    if today_screen_time == 0:
        insights.append({'icon': 'info', 'text': 'No screen time recorded today yet', 'severity': 'low'})

    if peak_hour_label:
        insights.append({
            'icon': 'clock',
            'text': f'Peak usage was {peak_hour_label}',
            'severity': 'low',
        })

    if today_screen_time > 0 and yesterday_screen_time > 0:
        diff_min = (today_screen_time - yesterday_screen_time) // 60_000
        if abs(diff_min) >= 15:
            severity = 'high' if abs(diff_min) >= 60 else 'medium'
            if diff_min > 0:
                insights.append({
                    'icon': 'trend_up',
                    'text': f'{diff_min} min more than yesterday',
                    'severity': severity,
                })
            else:
                insights.append({
                    'icon': 'trend_down',
                    'text': f'{-diff_min} min less than yesterday',
                    # Less usage is *good*, so it's worth surfacing but not alarming.
                    'severity': 'medium',
                })

    if top_category and yesterday_category_totals:
        today_val = int(category_totals.get(top_category, 0) or 0)
        yest_val = int(yesterday_category_totals.get(top_category, 0) or 0)
        if yest_val > 0 and today_val > 0:
            ratio = today_val / yest_val
            if ratio >= 1.4:
                pct = int((ratio - 1) * 100)
                insights.append({
                    'icon': 'trend_up',
                    'text': f'{top_category} usage up {pct}% vs yesterday',
                    'severity': 'high' if ratio >= 2.0 else 'medium',
                })
            elif ratio <= 0.6:
                pct = int((1 - ratio) * 100)
                insights.append({
                    'icon': 'trend_down',
                    'text': f'{top_category} usage down {pct}% vs yesterday',
                    'severity': 'medium',
                })

    if total_blocked_today == 0:
        insights.append({'icon': 'shield_ok', 'text': 'No apps were blocked today', 'severity': 'low'})
    else:
        n = total_blocked_today
        insights.append({
            'icon': 'shield_warn',
            'text': f'{n} app{"s were" if n > 1 else " was"} blocked today',
            'severity': 'high' if n >= 3 else 'medium',
        })

    if top_apps:
        insights.append({
            'icon': 'top_app',
            'text': f'Most used app: {top_apps[0]["name"]}',
            'severity': 'low',
        })

    _SEVERITY_ORDER = {'high': 0, 'medium': 1, 'low': 2}
    insights.sort(key=lambda it: _SEVERITY_ORDER.get(it.get('severity', 'low'), 2))
    insights = insights[:4]  # cap: 1 hero + up to 3 compact

    # Timestamp of today's most-recent ingest (epoch ms). The parent app uses
    # this to detect when a forced sync actually lands, and to show a human
    # "Last updated" line on the hero card.
    last_upload_at = None
    if today_report:
        ts = today_report.updated_at or today_report.created_at
        if ts:
            last_upload_at = int(ts.timestamp() * 1000)

    # Day-bookend timestamps (epoch ms) from the last device upload. Power
    # the "First 7:12a · Last 10:48p" strip on the parent UI.
    first_use_ts = None
    last_use_ts = None
    if today_report and isinstance(today_report.apps_data, dict):
        raw_first = today_report.apps_data.get('first_use_ts')
        raw_last = today_report.apps_data.get('last_use_ts')
        if isinstance(raw_first, (int, float)):
            first_use_ts = int(raw_first)
        if isinstance(raw_last, (int, float)):
            last_use_ts = int(raw_last)

    response = Response({
        'today_screen_time': today_screen_time,
        'yesterday_screen_time': yesterday_screen_time,
        'weekly_average': weekly_avg,
        'usage_label': usage_label,
        'usage_message': usage_message,
        'weekly_data': weekly_data,
        'hourly_data': hourly_data,
        'peak_hour': peak_hour,
        'peak_hour_label': peak_hour_label,
        'top_apps': top_apps,
        'category_breakdown': category_breakdown,
        'recent_blocked_attempts': recent_attempts,
        'total_blocked_today': total_blocked_today,
        'total_blocked_all': total_blocked_all,
        'insights': insights,
        'last_upload_at': last_upload_at,
        'first_use_ts': first_use_ts,
        'last_use_ts': last_use_ts,
    })
    # Prevent any proxy or client cache from serving a stale snapshot when the
    # parent pulls to refresh.
    response['Cache-Control'] = 'no-store, no-cache, must-revalidate'
    return response


@api_view(['GET'])
def get_app_usage_detail(request, device_id):
    """
    Returns all installed apps on the device with:
    - today's usage time (ms)
    - current block state (ALLOWED / BLOCKED; LIMITED reserved for future)
    - icon (base64)
    - semantic category (Games / Social / Communication / Education / Entertainment / Other)
    Used by the App Usage tab.
    """
    from commands.models import Command, AppLimit

    device = _get_device(device_id)
    if not device:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)

    # Blocked set: latest DONE BLOCK/UNBLOCK per package. We also remember the
    # reason of the most recent BLOCK so the parent UI can surface "why" on
    # blocked rows (and reuse it as context in the unblock confirm sheet).
    cmds = Command.objects.filter(
        device=device, status='DONE', type__in=['BLOCK', 'UNBLOCK']
    ).order_by('created_at')
    latest_cmd: dict[str, str] = {}
    last_block_reason: dict[str, str] = {}
    for c in cmds:
        latest_cmd[c.package_name] = c.type
        if c.type == 'BLOCK':
            last_block_reason[c.package_name] = c.reason or ''
    blocked_pkgs = {pkg for pkg, typ in latest_cmd.items() if typ == 'BLOCK'}

    # Active limits per package — drives the LIMITED state below. BLOCKED
    # always wins over LIMITED so a blocked app keeps its block visual even
    # if a limit row is still on file.
    limits_by_pkg: dict[str, AppLimit] = {
        l.package_name: l
        for l in AppLimit.objects.filter(device=device, active=True)
    }

    # Today's usage by package + android_category (from last ingest)
    today = timezone.localdate()
    today_report = AppUsageReport.objects.filter(device=device, date=today).first()
    usage_by_pkg: dict[str, int] = {}
    android_cat_by_pkg: dict[str, int | None] = {}
    if today_report and isinstance(today_report.apps_data, dict):
        for a in today_report.apps_data.get('apps', []) or []:
            pkg = a.get('package_name', '')
            if pkg:
                usage_by_pkg[pkg] = int(a.get('time_in_foreground') or 0)
                if a.get('android_category') is not None:
                    android_cat_by_pkg[pkg] = a.get('android_category')

    # Resolve categories for every installed app
    installed = device.installed_apps if isinstance(device.installed_apps, list) else []
    cat_map = resolve_categories_bulk(
        (entry.get('package_name', ''), android_cat_by_pkg.get(entry.get('package_name', '')))
        for entry in installed
    )

    apps = []
    for entry in installed:
        pkg = entry.get('package_name', '')
        if not pkg:
            continue
        name = entry.get('app_name', '') or pkg
        icon = entry.get('icon') or entry.get('iconBase64')
        is_blocked = pkg in blocked_pkgs
        limit = None if is_blocked else limits_by_pkg.get(pkg)
        if is_blocked:
            state_val = 'BLOCKED'
        elif limit is not None:
            state_val = 'LIMITED'
        else:
            state_val = 'ALLOWED'
        apps.append({
            'package_name': pkg,
            'app_name': name,
            'icon': icon,
            'time_ms': usage_by_pkg.get(pkg, 0),
            'is_blocked': is_blocked,
            'state': state_val,
            'category': cat_map.get(pkg, 'Other'),
            'block_reason': last_block_reason.get(pkg, '') if is_blocked else '',
            'limit_minutes': limit.daily_minutes if limit else None,
            'allowed_start_hour': limit.allowed_start_hour if limit else None,
            'allowed_end_hour': limit.allowed_end_hour if limit else None,
        })

    apps.sort(key=lambda a: (-a['time_ms'], a['app_name'].lower()))

    return Response({'apps': apps})
