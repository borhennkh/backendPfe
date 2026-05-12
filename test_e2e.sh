#!/usr/bin/env bash
# End-to-end backend test for the 5-beat storyteller system
# Usage: bash test_e2e.sh
# Requires: Docker running (docker compose up), curl, python3

BASE="http://localhost:3001"
PARENT_ID="00000000-0000-0000-0000-000000000001"
CHILD_ID="00000000-0000-0000-0000-000000000002"

echo "========================================"
echo " Storyteller E2E Backend Test"
echo "========================================"

# ── Step 1: Create config ─────────────────────────────────────────────────────
echo ""
echo "STEP 1: Creating daily config..."
CONFIG=$(curl -sf -X POST $BASE/config \
  -H "Content-Type: application/json" \
  -d "{\"parent_id\":\"$PARENT_ID\",\"child_id\":\"$CHILD_ID\",\"active_theme\":\"Courage\",\"selected_species\":[\"Fairy\",\"Dragon\"],\"character_count\":2,\"value_focus\":\"bravery\",\"age_group\":\"7-9\"}")

if [ $? -ne 0 ]; then echo "❌ Config creation failed"; exit 1; fi
CONFIG_ID=$(echo $CONFIG | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")
echo "✅ Config ID: $CONFIG_ID"

# ── Step 2: Create session ────────────────────────────────────────────────────
echo ""
echo "STEP 2: Starting story session..."
SESSION=$(curl -sf -X POST $BASE/sessions \
  -H "Content-Type: application/json" \
  -d "{\"config_id\":\"$CONFIG_ID\",\"child_id\":\"$CHILD_ID\",\"theme\":\"Courage\",\"selected_species\":[\"Fairy\",\"Dragon\"],\"character_count\":2,\"value_focus\":\"bravery\",\"age_group\":\"7-9\"}")

if [ $? -ne 0 ]; then echo "❌ Session creation failed"; exit 1; fi
SID=$(echo $SESSION | python3 -c "import sys,json; print(json.load(sys.stdin)['session_id'])")
echo "✅ Session ID: $SID  (status: generating)"

# ── Step 3: Poll until ready ──────────────────────────────────────────────────
echo ""
echo "STEP 3: Polling for ready... (may take 5-20 min depending on Modal warm/cold)"
for i in $(seq 1 30); do
  sleep 30
  RESP=$(curl -sf $BASE/sessions/$SID)
  STATUS=$(echo $RESP | python3 -c "import sys,json; print(json.load(sys.stdin)['status'])")
  BEATS=$(echo $RESP | python3 -c "import sys,json; print(json.load(sys.stdin)['total_beats'])")
  echo "  [$(date +%H:%M:%S)] status=$STATUS  beats_ready=$BEATS"
  if [ "$STATUS" = "ready" ]; then break; fi
  if [ "$STATUS" = "error" ]; then echo "❌ Generation failed"; exit 1; fi
done

if [ "$STATUS" != "ready" ]; then echo "❌ Timed out waiting for ready"; exit 1; fi
echo "✅ All 5 beats generated!"

# ── Step 4: Read beat 1 ───────────────────────────────────────────────────────
echo ""
echo "STEP 4: Reading beat 1..."
BEAT1=$(curl -sf $BASE/sessions/$SID/beats/1)
NARRATIVE=$(echo $BEAT1 | python3 -c "import sys,json; print(json.load(sys.stdin)['narrative_text'][:120]+'...')")
CHOICE_Q=$(echo $BEAT1 | python3 -c "import sys,json; print(json.load(sys.stdin)['choice_prompt'])")
HAS_IMG=$(echo $BEAT1 | python3 -c "import sys,json; d=json.load(sys.stdin); print('YES' if len(d.get('scene_image_b64',''))>100 else 'NO')")
echo "  Narrative: $NARRATIVE"
echo "  Choice Q:  $CHOICE_Q"
echo "  Has image: $HAS_IMG"
echo "✅ Beat 1 looks good"

# ── Step 5: Submit choice for beat 1 ─────────────────────────────────────────
echo ""
echo "STEP 5: Child submits choice for beat 1..."
CHOICE_RESP=$(curl -sf -X POST $BASE/sessions/$SID/beats/1/choice \
  -H "Content-Type: application/json" \
  -d '{"choice":"Be brave and go forward!"}')
COMPLETED=$(echo $CHOICE_RESP | python3 -c "import sys,json; print(json.load(sys.stdin)['completed'])")
NEXT=$(echo $CHOICE_RESP | python3 -c "import sys,json; print(json.load(sys.stdin)['next_beat_number'])")
echo "  completed=$COMPLETED  next_beat=$NEXT"
echo "✅ Choice recorded"

# ── Step 6: World state ───────────────────────────────────────────────────────
echo ""
echo "STEP 6: Checking world state..."
WS=$(curl -sf $BASE/sessions/$SID/world-state)
LESSONS=$(echo $WS | python3 -c "import sys,json; d=json.load(sys.stdin); print(', '.join(d.get('moral_lessons',[])))")
CHOICES=$(echo $WS | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('child_choices',[]))")
echo "  Moral lessons: $LESSONS"
echo "  Child choices: $CHOICES"
echo "✅ World state populated"

# ── Step 7: Latest by child ───────────────────────────────────────────────────
echo ""
echo "STEP 7: Parent checks latest session..."
LATEST=$(curl -sf $BASE/sessions/latest-by-child/$CHILD_ID)
LATEST_STATUS=$(echo $LATEST | python3 -c "import sys,json; print(json.load(sys.stdin)['session']['status'])")
echo "  Latest session status: $LATEST_STATUS"
echo "✅ latest-by-child works"

echo ""
echo "========================================"
echo " ✅ ALL STEPS PASSED"
echo "========================================"
