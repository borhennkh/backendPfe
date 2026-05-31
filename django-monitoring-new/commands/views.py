from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .models import Command, AppLimit, Routine, DeviceSchedule
from .serializers import CommandSerializer, AppLimitSerializer, RoutineSerializer, DeviceScheduleSerializer
from start_app.models import Device


def _coerce_minutes(raw):
    """Parse a daily_minutes input into a clean int or None.

    Accepts None, '', 0+ ints, and stringified ints. Anything outside the
    1..1440 range collapses to None so the UI can't accidentally store a
    nonsense limit (1440 = 24h, anything beyond is the same as no cap).
    """
    if raw in (None, ''):
        return None
    try:
        n = int(raw)
    except (TypeError, ValueError):
        return None
    if n <= 0 or n > 1440:
        return None
    return n


def _coerce_hour(raw, *, allow_24=False):
    if raw in (None, ''):
        return None
    try:
        n = int(raw)
    except (TypeError, ValueError):
        return None
    upper = 24 if allow_24 else 23
    if n < 0 or n > upper:
        return None
    return n

@api_view(['POST'])
def create_command(request):
    """Parent app calls this to block/unblock an app"""
    
    device_id = request.data.get('device_id')
    command_type = request.data.get('type')
    package_name = request.data.get('package_name')
    app_name = request.data.get('app_name', '')
    reason = (request.data.get('reason') or '')[:64]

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
        app_name=app_name,
        reason=reason if command_type == 'BLOCK' else '',
    )
    
    print(f"Command created: {command.id}")
    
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

@api_view(['POST'])
def request_sync(request):
    """Parent app asks the device to re-upload usage immediately.

    Enqueues a SYNC_NOW command which the device agent picks up on its next
    30-second poll. Deduplicated: if a PENDING SYNC_NOW already exists, we
    return its ID instead of piling on more.
    """
    device_id = request.data.get('device_id')
    if not device_id:
        return Response({'error': 'device_id required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)

    existing = Command.objects.filter(
        device=device, type='SYNC_NOW', status='PENDING'
    ).order_by('-created_at').first()
    if existing:
        return Response({
            'status': 'ok',
            'command_id': str(existing.id),
            'deduped': True,
        })

    command = Command.objects.create(
        device=device,
        type='SYNC_NOW',
        package_name='',
        app_name='',
    )
    return Response({
        'status': 'ok',
        'command_id': str(command.id),
        'deduped': False,
    })


@api_view(['POST'])
def lock_device(request):
    """Parent app sends an immediate device-lock command.

    Deduplicated like SYNC_NOW: if a PENDING LOCK_DEVICE already exists for
    this device, we return its ID instead of stacking duplicate commands.
    """
    device_id = request.data.get('device_id')
    if not device_id:
        return Response({'error': 'device_id required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)

    existing = Command.objects.filter(
        device=device, type='LOCK_DEVICE', status='PENDING'
    ).order_by('-created_at').first()
    if existing:
        return Response({
            'status': 'ok',
            'command_id': str(existing.id),
            'deduped': True,
        })

    command = Command.objects.create(
        device=device,
        type='LOCK_DEVICE',
        package_name='',
        app_name='',
    )
    return Response({
        'status': 'ok',
        'command_id': str(command.id),
        'deduped': False,
    })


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

    # Suppress the block for any app the child has bought (and the parent has
    # approved) temporary time on, until that time pass expires. The device
    # polls this endpoint, so the app unblocks now and re-blocks automatically
    # once the pass lapses. Best-effort: never let a shop hiccup break blocking.
    try:
        from gamification.services import active_time_pass_packages
        unlocked = active_time_pass_packages(device)
    except Exception:
        unlocked = set()

    blocked_apps = []
    for package_name, (typ, blocked_at, app_name) in latest.items():
        if typ != 'BLOCK':
            continue
        if package_name in unlocked:
            continue
        blocked_apps.append({
            'package_name': package_name,
            'app_name': app_name,
            'blocked_at': blocked_at.isoformat().replace('+00:00', 'Z'),
        })

    return Response({'blocked_apps': blocked_apps})


# ── App limits (Layer 2: the LIMITED state) ────────────────────────────────

@api_view(['GET'])
def list_limits(request, device_id):
    """All active per-app limits for this device. Used by the parent UI to
    paint the LIMITED state and surface the current rule on each row."""
    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)

    limits = AppLimit.objects.filter(device=device, active=True).order_by('package_name')
    return Response({'limits': AppLimitSerializer(limits, many=True).data})


@api_view(['POST'])
def upsert_limit(request):
    """Create or update a per-app limit. UPSERT keyed on (device, package_name)
    so the parent can re-tweak the rule without piling up rows."""
    device_id = request.data.get('device_id')
    package_name = request.data.get('package_name')
    app_name = request.data.get('app_name', '') or ''

    if not device_id:
        return Response({'error': 'device_id required'}, status=status.HTTP_400_BAD_REQUEST)
    if not package_name:
        return Response({'error': 'package_name required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)

    daily_minutes = _coerce_minutes(request.data.get('daily_minutes'))
    allowed_start = _coerce_hour(request.data.get('allowed_start_hour'))
    allowed_end = _coerce_hour(request.data.get('allowed_end_hour'), allow_24=True)

    # A limit needs at least one constraint to be meaningful. If the parent
    # somehow submits an empty rule, treat it as a clear instead of saving
    # an inert row that would still flip the app into LIMITED state.
    if daily_minutes is None and allowed_start is None and allowed_end is None:
        AppLimit.objects.filter(device=device, package_name=package_name).delete()
        return Response({'status': 'cleared'})

    # Hour window sanity: if both ends provided and equal, it's a 0-length
    # window (which would mean "never" — that's a Block, not a Limit). Fall
    # back to clearing the hour window in that case.
    if allowed_start is not None and allowed_end is not None and allowed_start == allowed_end:
        allowed_start = None
        allowed_end = None
        if daily_minutes is None:
            AppLimit.objects.filter(device=device, package_name=package_name).delete()
            return Response({'status': 'cleared'})

    limit, _ = AppLimit.objects.update_or_create(
        device=device,
        package_name=package_name,
        defaults={
            'app_name': app_name,
            'daily_minutes': daily_minutes,
            'allowed_start_hour': allowed_start,
            'allowed_end_hour': allowed_end,
            'active': True,
        },
    )
    return Response({'status': 'ok', 'limit': AppLimitSerializer(limit).data})


@api_view(['POST'])
def clear_limit(request):
    """Remove a per-app limit. Idempotent — missing rows are not an error."""
    device_id = request.data.get('device_id')
    package_name = request.data.get('package_name')

    if not device_id or not package_name:
        return Response(
            {'error': 'device_id and package_name required'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)

    AppLimit.objects.filter(device=device, package_name=package_name).delete()
    return Response({'status': 'ok'})


# ── Routines (Layer 3: named full-state snapshots) ─────────────────────────

@api_view(['GET'])
def list_routines(request, device_id):
    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)
    rows = Routine.objects.filter(device=device).order_by('name')
    return Response({'routines': RoutineSerializer(rows, many=True).data})


@api_view(['POST'])
def upsert_routine(request):
    device_id = request.data.get('device_id')
    name = (request.data.get('name') or '').strip()[:64]
    raw_rules = request.data.get('rules')
    routine_id = request.data.get('id')  # optional: updates the named row

    if not device_id or not name:
        return Response({'error': 'device_id and name required'}, status=status.HTTP_400_BAD_REQUEST)
    if not isinstance(raw_rules, list):
        return Response({'error': 'rules must be a list'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)

    cleaned = _sanitize_rules(raw_rules)

    # `id` is the canonical key when provided (supports renaming). Otherwise
    # we fall back to (device, name) which lets the client save a routine
    # without first looking up its id.
    if routine_id:
        routine = Routine.objects.filter(id=routine_id, device=device).first()
        if routine is None:
            return Response({'error': 'Routine not found'}, status=status.HTTP_404_NOT_FOUND)
        # Guard unique_together manually when renaming onto an existing name.
        if routine.name != name and Routine.objects.filter(device=device, name=name).exists():
            return Response(
                {'error': 'A routine with that name already exists'},
                status=status.HTTP_409_CONFLICT,
            )
        routine.name = name
        routine.rules = cleaned
        routine.save(update_fields=['name', 'rules', 'updated_at'])
    else:
        routine, _ = Routine.objects.update_or_create(
            device=device, name=name,
            defaults={'rules': cleaned},
        )
    return Response({'status': 'ok', 'routine': RoutineSerializer(routine).data})


@api_view(['POST'])
def delete_routine(request):
    device_id = request.data.get('device_id')
    routine_id = request.data.get('id')
    if not device_id or not routine_id:
        return Response({'error': 'device_id and id required'}, status=status.HTTP_400_BAD_REQUEST)
    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)
    Routine.objects.filter(id=routine_id, device=device).delete()
    return Response({'status': 'ok'})


@api_view(['POST'])
def apply_routine(request):
    """Apply a saved routine's full state to the device."""
    device_id = request.data.get('device_id')
    routine_id = request.data.get('id')
    if not device_id or not routine_id:
        return Response({'error': 'device_id and id required'}, status=status.HTTP_400_BAD_REQUEST)
    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)
    try:
        routine = Routine.objects.get(id=routine_id, device=device)
    except Routine.DoesNotExist:
        return Response({'error': 'Routine not found'}, status=status.HTTP_404_NOT_FOUND)

    rules = routine.rules if isinstance(routine.rules, list) else []
    counts = _apply_rules_to_device(device, rules)
    return Response({'status': 'ok', 'routine_id': str(routine.id), **counts})


@api_view(['POST'])
def apply_rules_direct(request):
    """Apply an ad-hoc rule set directly without a saved routine.

    Semantics are identical to apply_routine: the supplied rules become the
    complete target state and every package not mentioned is reset to Allowed.
    """
    device_id = request.data.get('device_id')
    raw_rules = request.data.get('rules')
    if not device_id:
        return Response({'error': 'device_id required'}, status=status.HTTP_400_BAD_REQUEST)
    if not isinstance(raw_rules, list):
        return Response({'error': 'rules must be a list'}, status=status.HTTP_400_BAD_REQUEST)
    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)

    cleaned = _sanitize_rules(raw_rules)
    counts = _apply_rules_to_device(device, cleaned)
    return Response({'status': 'ok', **counts})


# ── Device Schedule (global daily limit + active hours) ───────────────────────

@api_view(['GET'])
def get_device_schedule(request, device_id):
    """Parent app and child agent both call this to read the active schedule."""
    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)
    try:
        schedule = device.schedule
    except DeviceSchedule.DoesNotExist:
        return Response({'schedule': None})
    return Response({'schedule': DeviceScheduleSerializer(schedule).data})


@api_view(['POST'])
def upsert_device_schedule(request):
    """Parent app calls this to create or replace the global device schedule."""
    device_id = request.data.get('device_id')
    if not device_id:
        return Response({'error': 'device_id required'}, status=status.HTTP_400_BAD_REQUEST)
    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)

    daily_minutes  = _coerce_minutes(request.data.get('daily_minutes'))
    start_hour     = _coerce_hour(request.data.get('allowed_start_hour'))
    end_hour       = _coerce_hour(request.data.get('allowed_end_hour'), allow_24=True)
    applies_to_raw = request.data.get('applies_to', DeviceSchedule.APPLIES_ALL)
    applies_to     = applies_to_raw if applies_to_raw in (
        DeviceSchedule.APPLIES_ALL,
        DeviceSchedule.APPLIES_WEEKDAYS,
        DeviceSchedule.APPLIES_WEEKENDS,
    ) else DeviceSchedule.APPLIES_ALL

    schedule, _ = DeviceSchedule.objects.update_or_create(
        device=device,
        defaults={
            'daily_minutes':      daily_minutes,
            'allowed_start_hour': start_hour,
            'allowed_end_hour':   end_hour,
            'applies_to':         applies_to,
            'active':             True,
        },
    )
    return Response({'status': 'ok', 'schedule': DeviceScheduleSerializer(schedule).data})


@api_view(['POST'])
def clear_device_schedule(request):
    """Parent app calls this to delete the device schedule entirely."""
    device_id = request.data.get('device_id')
    if not device_id:
        return Response({'error': 'device_id required'}, status=status.HTTP_400_BAD_REQUEST)
    try:
        device = Device.objects.get(device_id=device_id)
    except Device.DoesNotExist:
        return Response({'error': 'Device not found'}, status=status.HTTP_404_NOT_FOUND)
    DeviceSchedule.objects.filter(device=device).delete()
    return Response({'status': 'ok'})


def _apply_rules_to_device(device, rules: list) -> dict:
    """Full-state apply: rules are the target; everything else resets to Allowed.

    Returns a dict with counts for the response body.
    """
    current_blocked = _current_blocked_packages(device)
    current_limits = {
        l.package_name: l
        for l in AppLimit.objects.filter(device=device, active=True)
    }

    touched_packages: set[str] = set()
    commands_created = 0
    limits_upserted = 0
    limits_cleared = 0

    for rule in rules:
        pkg = str(rule.get('package_name') or '').strip()
        if not pkg:
            continue
        touched_packages.add(pkg)
        app_name = str(rule.get('app_name') or '') or pkg
        target = str(rule.get('state') or 'ALLOWED').upper()

        if target == 'BLOCKED':
            if pkg in current_limits:
                AppLimit.objects.filter(device=device, package_name=pkg).delete()
                limits_cleared += 1
            if pkg not in current_blocked:
                Command.objects.create(
                    device=device, type='BLOCK',
                    package_name=pkg, app_name=app_name,
                    reason=str(rule.get('reason') or '')[:64],
                )
                commands_created += 1
        elif target == 'LIMITED':
            if pkg in current_blocked:
                Command.objects.create(
                    device=device, type='UNBLOCK',
                    package_name=pkg, app_name=app_name,
                )
                commands_created += 1
            AppLimit.objects.update_or_create(
                device=device, package_name=pkg,
                defaults={
                    'app_name': app_name,
                    'daily_minutes': _coerce_minutes(rule.get('daily_minutes')),
                    'allowed_start_hour': _coerce_hour(rule.get('allowed_start_hour')),
                    'allowed_end_hour': _coerce_hour(rule.get('allowed_end_hour'), allow_24=True),
                    'active': True,
                },
            )
            limits_upserted += 1
        else:  # ALLOWED
            if pkg in current_limits:
                AppLimit.objects.filter(device=device, package_name=pkg).delete()
                limits_cleared += 1
            if pkg in current_blocked:
                Command.objects.create(
                    device=device, type='UNBLOCK',
                    package_name=pkg, app_name=app_name,
                )
                commands_created += 1

    # Reset every currently-non-Allowed package not touched by the rules.
    for pkg in current_blocked - touched_packages:
        Command.objects.create(device=device, type='UNBLOCK', package_name=pkg, app_name=pkg)
        commands_created += 1
    for pkg in list(current_limits):
        if pkg in touched_packages:
            continue
        AppLimit.objects.filter(device=device, package_name=pkg).delete()
        limits_cleared += 1

    return {
        'commands_created': commands_created,
        'limits_upserted': limits_upserted,
        'limits_cleared': limits_cleared,
    }


def _current_blocked_packages(device) -> set[str]:
    """Latest DONE BLOCK/UNBLOCK per package — returns the set that's blocked."""
    cmds = Command.objects.filter(
        device=device, status='DONE', type__in=['BLOCK', 'UNBLOCK']
    ).order_by('created_at')
    latest: dict[str, str] = {}
    for c in cmds:
        latest[c.package_name] = c.type
    return {pkg for pkg, typ in latest.items() if typ == 'BLOCK'}


def _sanitize_rules(raw: list) -> list:
    """Drop unknown keys and clamp numeric fields. We trust the client to
    send valid package names but never the structure of the rule dict."""
    out = []
    for r in raw:
        if not isinstance(r, dict):
            continue
        pkg = str(r.get('package_name') or '').strip()
        if not pkg:
            continue
        state_val = str(r.get('state') or 'ALLOWED').upper()
        if state_val not in ('ALLOWED', 'LIMITED', 'BLOCKED'):
            state_val = 'ALLOWED'
        clean = {
            'package_name': pkg,
            'app_name': str(r.get('app_name') or '')[:255],
            'state': state_val,
        }
        if state_val == 'BLOCKED':
            clean['reason'] = str(r.get('reason') or '')[:64]
        elif state_val == 'LIMITED':
            clean['daily_minutes'] = _coerce_minutes(r.get('daily_minutes'))
            clean['allowed_start_hour'] = _coerce_hour(r.get('allowed_start_hour'))
            clean['allowed_end_hour'] = _coerce_hour(r.get('allowed_end_hour'), allow_24=True)
        out.append(clean)
    return out