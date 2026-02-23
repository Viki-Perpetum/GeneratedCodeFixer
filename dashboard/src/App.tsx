import { useState } from 'react'
import { Upload, FileSearch, TrendingUp } from 'lucide-react'
import Dashboard from './components/Dashboard'
import UploadSection from './components/UploadSection'

export type AnalysisReport = {
  metadata: {
    project_name: string
    analyzed_at: string
    analyzer_version: string
  }
  score: {
    overall: number
    total_issues: number
    critical: number
    high: number
    medium: number
    low: number
  }
  results: Record<string, any>
}

function App() {
  const [report, setReport] = useState<AnalysisReport | null>(null)
  const [loading, setLoading] = useState(false)

  const handleReportLoad = (loadedReport: AnalysisReport) => {
    setReport(loadedReport)
  }

  return (
    <div className="min-h-screen py-12 px-4">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="text-center mb-12">
          <div className="flex items-center justify-center gap-3 mb-4">
            <FileSearch className="w-12 h-12 text-white" />
            <h1 className="text-5xl font-bold text-white">
              Lovable Analyzer
            </h1>
          </div>
          <p className="text-xl text-purple-100">
            Analyze and upgrade your Lovable-generated React projects
          </p>
          <p className="text-purple-200 mt-2">
            Bachelor Thesis Project - Automated Quality Assessment Tool
          </p>
        </div>

        {/* Main Content */}
        {!report ? (
          <UploadSection onReportLoad={handleReportLoad} loading={loading} setLoading={setLoading} />
        ) : (
          <Dashboard report={report} onReset={() => setReport(null)} />
        )}

        {/* Footer */}
        <div className="mt-16 text-center text-purple-100 text-sm">
          <p>Built for analyzing Lovable-generated React codebases</p>
          <p className="mt-1">Identifies security issues, missing tests, performance problems, and more</p>
        </div>
      </div>
    </div>
  )
}

export default App
