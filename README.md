# Lovable Analyzer - Bachelor Thesis Project

**Automated Quality Assessment Tool for Lovable-Generated React Projects**

A comprehensive analysis tool that identifies security vulnerabilities, missing tests, performance issues, and code quality problems in AI-generated React codebases.

---

## 🎯 Project Overview

This tool is built for a bachelor thesis focused on analyzing and upgrading Lovable-generated React projects. It consists of:

- **Python CLI Analyzer** - Deep code analysis engine
- **React Dashboard** - Beautiful visualization of results
- **Docker Setup** - Easy deployment

---

## 🏗️ Architecture

```
lovable-analyzer/
├── analyzer/              # Python backend
│   ├── checks/            # Analysis modules
│   │   ├── security.py    # Security vulnerabilities
│   │   ├── testing.py     # Test coverage
│   │   ├── performance.py # Performance issues
│   │   ├── validation.py  # Input validation
│   │   ├── infrastructure.py # Infrastructure config
│   │   └── audit.py       # Audit logging
│   ├── main.py            # CLI entry point
│   └── output/            # Generated reports
│
├── dashboard/             # React frontend
│   ├── src/
│   │   ├── components/    # UI components
│   │   └── App.tsx        # Main app
│   └── public/            # Static files
│
└── docker-compose.yml     # Container orchestration
```

---

## 🚀 Quick Start

### Option 1: Docker Compose (Recommended)

1. **Clone and navigate:**
   ```bash
   cd lovable-analyzer
   ```

2. **Start the dashboard:**
   ```bash
   docker-compose up
   ```

3. **Open browser:**
   ```
   http://localhost:5173
   ```

### Option 2: Manual Setup

**Python Analyzer:**
```bash
cd analyzer
pip install -r requirements.txt
python main.py /path/to/your/lovable-project
```

**React Dashboard:**
```bash
cd dashboard
npm install
npm run dev
```

---

## 📊 Usage

### Analyze a Lovable Project

```bash
# Navigate to analyzer directory
cd analyzer

# Run analysis on your Lovable project
python main.py ../Project1

# Or specify custom output path
python main.py ../Project1 --output ../dashboard/public/report.json

# Verbose mode for debugging
python main.py ../Project1 --verbose
```

### View Results

1. Start the dashboard (Docker or npm)
2. Upload the generated `output/report.json`
3. OR click "Load Sample Report" to see an example

---

## 📈 What It Analyzes

### 1. **Security Issues (Critical)**
- ✅ Hardcoded secrets in code
- ✅ .env file in git repository
- ✅ Missing security headers (CSP, HSTS, X-Frame-Options)
- ✅ localStorage auth token storage (XSS risk)
- ✅ Exposed database ports

### 2. **Testing Coverage**
- ✅ Missing test files (0% coverage detection)
- ✅ No test framework configured
- ✅ Missing CI/CD test automation
- ✅ No E2E testing setup

### 3. **Performance Optimizations**
- ✅ No code splitting / lazy loading
- ✅ Missing React.memo, useMemo
- ✅ No pagination on large datasets
- ✅ Bundle size optimization

### 4. **Input Validation**
- ✅ Zod installed but unused
- ✅ Forms without validation schemas
- ✅ Poor error handling (console.error vs user feedback)
- ✅ Missing error boundaries

### 5. **Infrastructure**
- ✅ Missing .env.example
- ✅ Hardcoded Docker secrets
- ✅ Dependency vulnerabilities
- ✅ CORS misconfiguration

### 6. **Audit Logging**
- ✅ Audit UI without implementation
- ✅ Login/logout not tracked
- ✅ No error monitoring (Sentry, etc.)
- ✅ console.log statements in production

---

## 📄 Sample Output

```json
{
  "metadata": {
    "project_name": "Project1",
    "analyzed_at": "2026-02-23T10:30:00",
    "analyzer_version": "1.0.0"
  },
  "score": {
    "overall": 42.5,
    "total_issues": 48,
    "critical": 8,
    "high": 15,
    "medium": 18,
    "low": 7
  },
  "results": {
    "security": { ... },
    "testing": { ... },
    ...
  }
}
```

---

## 🎓 Thesis Use Cases

### Analyze Multiple Projects

```bash
# Analyze all 5 thesis projects
for project in Project1 Project2 Project3 Project4 Project5; do
  python analyzer/main.py ../$project --output results/$project-report.json
done
```

### Compare Before/After

1. Run analysis before fixes → `before-report.json`
2. Implement upgrades
3. Run analysis after fixes → `after-report.json`
4. Compare scores in dashboard

---

## 🐳 Docker Commands

```bash
# Start services
docker-compose up

# Start in background
docker-compose up -d

# View logs
docker-compose logs -f dashboard

# Stop services
docker-compose down

# Rebuild after changes
docker-compose up --build
```

---

## 🛠️ Development

### Add New Check

1. Create new checker in `analyzer/checks/your_check.py`
2. Extend `BaseChecker` class
3. Import in `analyzer/main.py`
4. Run and test

Example:
```python
from .base import BaseChecker

class YourChecker(BaseChecker):
    def run(self):
        # Your analysis logic
        self.add_issue('high', 'Title', 'Description', fix='How to fix')

        return {
            'summary': self.get_summary(),
            'issues': self.issues
        }
```

### Customize Dashboard

Edit components in `dashboard/src/components/`:
- `Dashboard.tsx` - Main layout
- `IssuesList.tsx` - Issue display
- `ScoreGauge.tsx` - Score visualization

---

## 📋 Requirements

### Python Analyzer
- Python 3.11+
- click
- PyYAML
- colorama

### React Dashboard
- Node.js 20+
- React 18
- Vite
- Tailwind CSS

---

## 🎯 Scoring System

```
Overall Score = 100 - (Critical × 15) - (High × 5) - (Medium × 2) - (Low × 0.5)

Ratings:
- 80-100: Excellent ✅
- 60-79:  Needs Improvement ⚠️
- 0-59:   Critical Issues ❌
```

---

## 📊 Dashboard Features

- 📈 **Score Gauge** - Visual score representation
- 🔍 **Category Breakdown** - Security, Testing, Performance, etc.
- 📝 **Issue Details** - File paths, line numbers, suggested fixes
- 📁 **JSON Upload** - Load any analysis report
- 🎨 **Beautiful UI** - Modern, responsive design

---

## 🚨 Common Issues

### Port Already in Use
```bash
# Change port in docker-compose.yml
ports:
  - "5174:5173"  # Use different host port
```

### npm install fails
```bash
# Clear cache
npm cache clean --force
rm -rf node_modules package-lock.json
npm install
```

### Python dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 📝 Thesis Documentation

This tool demonstrates:
1. ✅ **Problem Identification** - Systematic analysis of Lovable gaps
2. ✅ **Automated Testing** - Scalable quality assessment
3. ✅ **Data Visualization** - Clear presentation of results
4. ✅ **Full-Stack Development** - Python + React integration
5. ✅ **Containerization** - Docker deployment

---

## 🎓 Academic Context

**Research Question:**
"How can we systematically improve the quality of AI-generated React code?"

**Contribution:**
This tool provides a methodology and implementation for automatically identifying and categorizing quality issues in Lovable-generated projects.

---

## 📞 Support

For thesis-related questions or issues, refer to the generated reports and this documentation.

---

## 📜 License

Academic/Research Use - Bachelor Thesis Project

---

Built with ❤️ for analyzing and upgrading Lovable projects
