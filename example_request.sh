#!/usr/bin/env bash
# Quick manual test of the running API.
# Usage: bash example_request.sh

curl -s http://127.0.0.1:8000/health
echo -e "\n---\n"

curl -s -X POST http://127.0.0.1:8000/chat \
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
  }' | python3 -m json.tool
