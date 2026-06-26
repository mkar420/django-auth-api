#!/bin/bash
# Simple API test script — run: bash test_api.sh

BASE="http://127.0.0.1:8000"

echo "=== Step 1: Register ==="
RESP=$(curl -s -X POST "$BASE/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","email":"test@example.com","password":"demo12345"}')
echo "$RESP"

# If register fails (user exists), try login
if echo "$RESP" | grep -q "already"; then
  echo ""
  echo "=== User exists, logging in instead ==="
  RESP=$(curl -s -X POST "$BASE/api/auth/login" \
    -H "Content-Type: application/json" \
    -d '{"username":"testuser","password":"demo12345"}')
  echo "$RESP"
fi

TOKEN=$(echo "$RESP" | python3 -c "import sys,json; print(json.load(sys.stdin).get('token',''))" 2>/dev/null)

if [ -z "$TOKEN" ]; then
  echo ""
  echo "ERROR: Could not get token. Is the server running?"
  echo "Run: python manage.py runserver"
  exit 1
fi

echo ""
echo "=== Step 2: Search for 'smartphone' ==="
curl -s "$BASE/api/products/search?q=smartphone&limit=3" \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool

echo ""
echo "=== Done! ==="
