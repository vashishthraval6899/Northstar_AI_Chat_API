#!/usr/bin/env bash
# Demonstrates a 3-question conversation where follow-ups remember earlier answers.
# Usage: bash example_conversation.sh
set -e

BASE_URL="http://127.0.0.1:8000"

echo "=== Turn 1: starting a new conversation (business_context required) ==="
RESPONSE=$(curl -s -X POST "$BASE_URL/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "business_context": {
      "sales_analysis": {
        "last_30_days_revenue": 42500,
        "previous_30_days_revenue": 51200,
        "trend": "declining",
        "pct_change": -16.98
      },
      "product_analysis": {
        "top_products": ["Product A", "Product B"],
        "declining_products": ["Product C"]
      },
      "expense_analysis": {
        "top_rising_expense": "Marketing",
        "increase_pct": 22
      },
      "inventory_analysis": {
        "excess_stock": ["Product D"],
        "low_stock": ["Product B"]
      },
      "kpis": {
        "gross_margin_pct": 34,
        "customer_retention_pct": 61
      },
      "ai_recommendations": [
        "Restock Product B before end of month",
        "Reduce marketing spend on underperforming channel X"
      ]
    },
    "user_question": "Why are my sales decreasing and what should I do about it?"
  }')
echo "$RESPONSE" | python3 -m json.tool

SESSION_ID=$(echo "$RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['session_id'])")
echo -e "\n>>> session_id: $SESSION_ID\n"

echo "=== Turn 2: follow-up (same session_id, no business_context needed) ==="
curl -s -X POST "$BASE_URL/chat" \
  -H "Content-Type: application/json" \
  -d "{\"session_id\": \"$SESSION_ID\", \"user_question\": \"Of the actions you just gave me, which one should I do first?\"}" \
  | python3 -m json.tool

echo -e "\n=== Turn 3: another follow-up, referencing the earlier answer ==="
curl -s -X POST "$BASE_URL/chat" \
  -H "Content-Type: application/json" \
  -d "{\"session_id\": \"$SESSION_ID\", \"user_question\": \"Turn that into a simple 7-day plan.\"}" \
  | python3 -m json.tool

echo -e "\n=== Inspect stored history for this session ==="
curl -s "$BASE_URL/chat/$SESSION_ID/history" | python3 -m json.tool

echo -e "\n=== Reset the session ==="
curl -s -X POST "$BASE_URL/chat/$SESSION_ID/reset" | python3 -m json.tool
