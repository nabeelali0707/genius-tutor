#!/bin/bash
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m' # No Color
PASS="${GREEN}✓${NC}"
FAIL="${RED}✗${NC}"

BASE_URL="http://localhost:8000"
echo "=== Genius Tutor Backend Verification ==="

# 1. Health Check
echo -n "1. Health check... "
if curl -s "$BASE_URL/health" | grep -q '"status":"ok"'; then
  echo -e "$PASS"
else
  echo -e "$FAIL (is uvicorn running? port 8000?)"
fi

# 2. Fallback test for all four modes
echo -n "2. ELI5 fallback... "
RESP=$(curl -s -X POST "$BASE_URL/transform" -H 'Content-Type: application/json' -d '{"text":"Blockchain sharding","mode":"eli5"}')
if echo "$RESP" | grep -q '"fallback_used":true\|"explanation"'; then
  echo -e "$PASS"
else
  echo -e "$FAIL got: $RESP"
fi

echo -n "3. Mind Map fallback... "
RESP=$(curl -s -X POST "$BASE_URL/transform" -H 'Content-Type: application/json' -d '{"text":"Blockchain sharding","mode":"mindmap"}')
if echo "$RESP" | grep -q '"mermaid_code"'; then
  echo -e "$PASS"
else
  echo -e "$FAIL got: $RESP"
fi

echo -n "4. Socratic fallback... "
RESP=$(curl -s -X POST "$BASE_URL/transform" -H 'Content-Type: application/json' -d '{"text":"Blockchain sharding","mode":"socratic"}')
if echo "$RESP" | grep -q '"dialogue"'; then
  echo -e "$PASS"
else
  echo -e "$FAIL got: $RESP"
fi

echo -n "5. Rap Battle fallback... "
RESP=$(curl -s -X POST "$BASE_URL/transform" -H 'Content-Type: application/json' -d '{"text":"Blockchain sharding","mode":"rap"}')
if echo "$RESP" | grep -q '"verses"'; then
  echo -e "$PASS"
else
  echo -e "$FAIL got: $RESP"
fi

# 3. Live Hugging Face test (only if DEMO_MODE=false)
echo -n "6. Live HF call (may take 10-30s)... "
RESP=$(curl -s --max-time 40 -X POST "$BASE_URL/transform" -H 'Content-Type: application/json' -d '{"text":"Explain gravity simply","mode":"eli5"}')
if echo "$RESP" | grep -q '"fallback_used":false'; then
  echo -e "$PASS (live generation successful)"
elif echo "$RESP" | grep -q '"fallback_used":true'; then
  echo -e "${RED}↻ Fallback used (HF unreachable, but system healthy)${NC}"
else
  echo -e "$FAIL got: $RESP"
fi

echo "=== Verification complete ==="
