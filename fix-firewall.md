 glance, and takes half the vertical space.

  The hourly bar chart's peak hour glow is good. Add a vertical "now"
  hairline at the current hour (a 1px Color(0xFFE2D9FF) line with a small
  "Now" label above it).

  ---
  8. Controls tab — swipe-to-block

  Current: App list in app_usage_screen.dart — tapping each app opens a
  bottom sheet to change state.

  Change: Add Dismissible-style swipe gestures on each app list item:
  - Swipe left → reveal red "Block" background + lock icon → on release,
  blocks app immediately
  - Swipe right → reveal green "Allow" background + check icon → on
  release, allows app

  For apps already blocked, swipe right = allow. For allowed apps, swipe
  left = block. This is the boldest interaction change in this plan and the
   one that will feel most native/iOS-like. Keep the tap-to-open sheet for
  anything beyond block/allow (time limits, schedule).

  The bulk action bar when multiple apps are selected should be a
  dark-themed pill bar that floats above the nav pill (Positioned(bottom:
  kNavHeight + kNavGap + 16)).

  ---
  9. Settings — profile card + danger zone

  Current: Profile section at top with avatar circle, name, email, small
  "Edit" badge.

  Changes:

  Profile card:
  - Full-width card with purple gradient header strip (60px high, same
  gradient as hero card)
  - Avatar sits half-overlapping the strip (negative margin -30px)
  - Below avatar: name w700 18px, email w400 13px muted
  - Tap anywhere on the card (not just the badge) to edit

  Danger zone:
  - New section at the bottom: a container with red border:
  Border.all(color: Color(0xFFE53E3E).withAlpha(40)), borderRadius: 16,
  red-tinted background Color(0xFFFFF5F5)
  - Section header: DANGER ZONE in red 11px all-caps
  - Single tile: "Log out" with Icons.logout_rounded in red
  - This visual separation signals "this is serious" without needing a
  heavy dialog

  ---
  10. App-wide: haptic feedback

  Current: Only nav tab switches trigger HapticFeedback.selectionClick().

  Add HapticFeedback.lightImpact() on:
  - Confirming an action (block app, save name, change password)
  - Switching child profile in the device management sheet
  - Opening a story session
  - Toggling any on/off switch

  HapticFeedback.mediumImpact() on:
  - Destructive confirm (logout press)

  This costs nothing, adds perceived quality.

  ---
  11. NEW FEATURE: "Lock now" — instant lockdown

  Where: A floating action button in the Controls tab
  (app_usage_screen.dart), positioned above the nav pill on the right side.

  What: A red FloatingActionButton.small with Icons.lock_rounded. Tapping
  it shows the new ConfirmSheet with:

  ▎ "Lock all apps now?"
  ▎ "Your child's device will be blocked until you unlock it manually."

  On confirm → calls a new POST /monitoring/devices/{id}/lock endpoint →
  sets device.isLocked = true → the hero card on home shows a 🔒 Locked
  badge overlaid, and the FAB changes to a green "Unlock" button.

  This is the highest-value feature addition. Parents' #1 impulse is "I
  want to cut them off right now" — this makes that immediate.

  Backend needed: One endpoint on the Django monitoring service, one flag
  on DjangoDevice.

  ---
  12. Activity history screen — redesign reason badges

  Current: PARENT_BLOCKED, DAILY_BUDGET_REACHED, OUTSIDE_ALLOWED_HOURS
  shown as text badges.

  Change: Replace with icon-first compact chips:
  - PARENT_BLOCKED → Icons.block_rounded + "Blocked" (red)
  - DAILY_BUDGET_REACHED → Icons.timer_off_rounded + "Limit" (orange)
  - OUTSIDE_ALLOWED_HOURS → Icons.bedtime_rounded + "Hours" (blue)

  Also: the date group headers (currently plain text) should be sticky —
  use a SliverPersistentHeader or wrap in CustomScrollView with SliverList.

  ---
  Implementation priority

  ┌──────────┬────────────────────────────────────────────┬────────┐
  │ Priority │                    Item                    │ Effort │
  ├──────────┼────────────────────────────────────────────┼────────┤
  │ 1        │ Custom Toast system                        │ Medium │
  ├──────────┼────────────────────────────────────────────┼────────┤
  │ 2        │ ConfirmSheet (replaces AlertDialog)        │ Medium │
  ├──────────┼────────────────────────────────────────────┼────────┤
  │ 3        │ Hero card: animated counter + online pulse │ Small  │
  ├──────────┼────────────────────────────────────────────┼────────┤
  │ 4        │ Settings: profile card + danger zone       │ Small  │
  ├──────────┼────────────────────────────────────────────┼────────┤
  │ 5        │ Story card redesign                        │ Small  │
  ├──────────┼────────────────────────────────────────────┼────────┤
  │ 6        │ Category stacked pill bar                  │ Medium │
  ├──────────┼────────────────────────────────────────────┼────────┤
  │ 7        │ Skeleton loaders                           │ Medium │
  ├──────────┼────────────────────────────────────────────┼────────┤
  │ 8        │ Haptic feedback additions                  │ Tiny   │
  ├──────────┼────────────────────────────────────────────┼────────┤
  │ 9        │ Swipe-to-block in Controls                 │ Large  │
  ├──────────┼────────────────────────────────────────────┼────────┤
  │ 10       │ "Lock now" FAB + backend endpoint          │ Large  │
  └──────────┴────────────────────────────────────────────┴────────┘

  ---
  Want me to start implementing? I'd suggest doing the Toast system +
  ConfirmSheet first (they affect every screen), then the hero card counter
   + online pulse (high visibility), then settings redesign. I can do all
  three in one shot.