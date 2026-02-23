#!/bin/bash
# Quick script to analyze a project and view results

if [ -z "$1" ]; then
  echo "Usage: ./analyze.sh /path/to/project"
  exit 1
fi

PROJECT_PATH=$1

echo "🔍 Analyzing $PROJECT_PATH..."

# Run Python analyzer
python analyzer/main.py "$PROJECT_PATH" --output dashboard/public/report.json

if [ $? -eq 0 ]; then
  echo "✅ Analysis complete!"
  echo "📊 Report saved to: dashboard/public/report.json"
  echo ""
  echo "To view results:"
  echo "  1. cd dashboard && npm run dev"
  echo "  2. Open http://localhost:5173"
else
  echo "❌ Analysis failed"
  exit 1
fi
