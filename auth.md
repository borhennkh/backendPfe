 My proposed plan

  Phase 1 — Bottom navigation bar (highest impact, enables everything else)

  Replace the current tap-a-card-to-navigate pattern with a 4-tab bottom
  bar:



  - Home — existing dashboard, unchanged
  - Controls — existing AppUsageScreen (app blocking, templates, routines).
   Currently reachable only from home cards
  - Activity — existing DeviceUsageScreen + blocked attempts history
  (reachable only from home cards right now)
  - Settings — new screen (Phase 2)

  This is a pure navigation restructure — no new backend needed, just
  wrapping the existing screens in a Scaffold with a BottomNavigationBar
  and a MainShell widget.

  Phase 2 — Settings screen (medium effort)

  Simple scrollable screen with:
  - Profile section — avatar, first/last name, email (read-only, with
  "Change password" that opens a simple dialog calling the auth API)
  - Children section — list of linked children with quick Add button
  (replaces device management sheet)
  - Preferences section — future home for notifications toggle, theme
  - Danger zone — Logout (move out of the hidden bottom sheet)

  Phase 3 — Global screen time limits (backend + flutter, medium-high
  effort)

  A new "Schedule" tab or section inside Controls:
  - Set a daily screen time budget (e.g. 3h/day), stored on the backend,
  enforced by the child app
  - Set bedtime lockdown (e.g. device locks at 9pm), separate from the
  Bedtime template
  - Per-day-of-week config (stricter on school days, relaxed on weekends)

  This needs a new Django model + new commands + child app support.

  Phase 4 — Activity history screen (low backend effort)

  Full-screen list of all blocked attempts + limit-hits, with:
  - Date range picker (Today / This week / This month)
  - Filter by app or reason type
  - Simple timeline view grouped by day

  Backend already has the data (blocked-attempts endpoint), just needs a
  richer screen.

  ---
  What I'd skip for now

  - Push notifications (needs Firebase setup — separate project)
  - Story history (needs new backend endpoint)
  - Sport stats from parent side (child-side feature, complex)
  - Multi-child dashboard (useful only with 2+ children)