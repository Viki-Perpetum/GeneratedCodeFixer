import { useState } from 'react'
import { ChevronDown, ChevronRight, AlertTriangle, AlertCircle, Info, FileText, Wrench } from 'lucide-react'

interface Issue {
  severity: string
  title: string
  description: string
  file?: string
  line?: number
  fix?: string
}

interface Props {
  category: string
  summary: {
    critical: number
    high: number
    medium: number
    low: number
  }
  issues: Issue[]
}

export default function IssuesList({ category, summary, issues }: Props) {
  const [expanded, setExpanded] = useState(true)

  const totalIssues = summary.critical + summary.high + summary.medium + summary.low

  if (totalIssues === 0) {
    return null
  }

  const getSeverityIcon = (severity: string) => {
    switch (severity) {
      case 'critical':
        return <AlertTriangle className="w-5 h-5 text-red-600" />
      case 'high':
        return <AlertCircle className="w-5 h-5 text-yellow-600" />
      case 'medium':
        return <Info className="w-5 h-5 text-blue-600" />
      default:
        return <Info className="w-5 h-5 text-gray-600" />
    }
  }

  const getSeverityBadge = (severity: string) => {
    const classes = {
      critical: 'bg-red-100 text-red-800 border-red-300',
      high: 'bg-yellow-100 text-yellow-800 border-yellow-300',
      medium: 'bg-blue-100 text-blue-800 border-blue-300',
      low: 'bg-gray-100 text-gray-800 border-gray-300',
    }

    return (
      <span className={`px-2 py-1 rounded text-xs font-semibold border ${classes[severity as keyof typeof classes]}`}>
        {severity.toUpperCase()}
      </span>
    )
  }

  return (
    <div className="bg-white rounded-2xl shadow-xl overflow-hidden">
      {/* Header */}
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between p-6 hover:bg-gray-50 transition-colors"
      >
        <div className="flex items-center gap-4">
          {expanded ? <ChevronDown className="w-6 h-6 text-gray-400" /> : <ChevronRight className="w-6 h-6 text-gray-400" />}
          <h2 className="text-2xl font-bold text-gray-800 capitalize">
            {category}
          </h2>
          <span className="text-gray-500">
            ({totalIssues} {totalIssues === 1 ? 'issue' : 'issues'})
          </span>
        </div>

        <div className="flex gap-2">
          {summary.critical > 0 && (
            <span className="px-3 py-1 bg-red-100 text-red-800 rounded-full text-sm font-semibold">
              {summary.critical} Critical
            </span>
          )}
          {summary.high > 0 && (
            <span className="px-3 py-1 bg-yellow-100 text-yellow-800 rounded-full text-sm font-semibold">
              {summary.high} High
            </span>
          )}
          {summary.medium > 0 && (
            <span className="px-3 py-1 bg-blue-100 text-blue-800 rounded-full text-sm font-semibold">
              {summary.medium} Medium
            </span>
          )}
        </div>
      </button>

      {/* Issues List */}
      {expanded && (
        <div className="border-t border-gray-200">
          {issues.map((issue, index) => (
            <div
              key={index}
              className="p-6 border-b border-gray-100 last:border-b-0 hover:bg-gray-50 transition-colors"
            >
              <div className="flex items-start gap-4">
                <div className="flex-shrink-0 mt-1">
                  {getSeverityIcon(issue.severity)}
                </div>

                <div className="flex-1">
                  <div className="flex items-start justify-between mb-2">
                    <h3 className="text-lg font-semibold text-gray-800">
                      {issue.title}
                    </h3>
                    {getSeverityBadge(issue.severity)}
                  </div>

                  <p className="text-gray-600 mb-3">{issue.description}</p>

                  {issue.file && (
                    <div className="flex items-center gap-2 text-sm text-gray-500 mb-2">
                      <FileText className="w-4 h-4" />
                      <code className="bg-gray-100 px-2 py-1 rounded">
                        {issue.file}
                        {issue.line && `:${issue.line}`}
                      </code>
                    </div>
                  )}

                  {issue.fix && (
                    <div className="mt-3 p-3 bg-green-50 border border-green-200 rounded-lg">
                      <div className="flex items-start gap-2">
                        <Wrench className="w-4 h-4 text-green-600 mt-0.5 flex-shrink-0" />
                        <div>
                          <div className="font-semibold text-green-900 text-sm mb-1">
                            Suggested Fix:
                          </div>
                          <div className="text-sm text-green-800">
                            {issue.fix}
                          </div>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
