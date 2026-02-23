# 🚀 Quick Start Guide

Get up and running in 5 minutes!

## Step 1: Install Dependencies

### Python Analyzer
```bash
cd analyzer
pip install -r requirements.txt
cd ..
```

### React Dashboard
```bash
cd dashboard
npm install
cd ..
```

## Step 2: Analyze Your First Project

```bash
# Analyze Project1 (the example Lovable project)
python analyzer/main.py ../Project1

# Output will be in: analyzer/output/report.json
```

Expected output:
```
🔍 Analyzing Lovable Project: /home/viki/Project1

Running security checks... ✓
Running testing checks... ✓
Running performance checks... ✓
Running validation checks... ✓
Running infrastructure checks... ✓
Running audit checks... ✓

============================================================
📊 ANALYSIS COMPLETE
============================================================
Overall Score: 42.5/100 ✗

Issues Found:
  ❌ 8 Critical
  ⚠  15 High
  ℹ  18 Medium
  •  7 Low

📄 Full report saved to: analyzer/output/report.json
============================================================
```

## Step 3: View Results in Dashboard

### Option A: With Docker
```bash
docker-compose up
```
Then open: http://localhost:5173

### Option B: Manually
```bash
cd dashboard
npm run dev
```
Then open: http://localhost:5173

## Step 4: Load Report

In the dashboard:
1. Click "Click to upload report.json"
2. Select `analyzer/output/report.json`
3. OR click "Load Sample Report" to see an example

## 🎯 All-in-One Command

Use the helper script:
```bash
./analyze.sh ../Project1
cd dashboard && npm run dev
```

## 📝 Next Steps

1. **Analyze all 5 thesis projects:**
   ```bash
   python analyzer/main.py ../Project1 --output results/project1.json
   python analyzer/main.py ../Project2 --output results/project2.json
   # ... etc
   ```

2. **Compare results** by loading different JSON files in the dashboard

3. **Fix issues** based on suggestions, then re-analyze

4. **Document improvements** for your thesis

## 🐛 Troubleshooting

### "python: command not found"
```bash
python3 analyzer/main.py ../Project1
```

### "npm: command not found"
Install Node.js 20+: https://nodejs.org/

### Port 5173 already in use
```bash
# In dashboard/vite.config.ts, change:
server: {
  port: 5174  // or any other port
}
```

---

You're ready to analyze! 🎉
