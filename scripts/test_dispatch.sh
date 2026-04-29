#!/bin/bash
set -e

BASE_URL="${BASE_URL:-http://localhost:8000}"

echo "=== POST /dispatch ==="
DISPATCH_RESPONSE=$(curl -sf -X POST "$BASE_URL/dispatch" \
  -H "Content-Type: application/json" \
  -d '{
    "transcript": "Hi, my kitchen sink has been leaking under the cabinet, water is all over the floor. I am in San Francisco, can you send someone?",
    "customer_call_id": "call_test_001",
    "customer_phone": "+14155550199"
  }')

echo "$DISPATCH_RESPONSE" | python3 -m json.tool

JOB_ID=$(echo "$DISPATCH_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin)['job_id'])")

echo ""
echo "=== POST /next-candidate (job_id=$JOB_ID) ==="
curl -sf -X POST "$BASE_URL/next-candidate" \
  -H "Content-Type: application/json" \
  -d "{\"job_id\": $JOB_ID}" | python3 -m json.tool
