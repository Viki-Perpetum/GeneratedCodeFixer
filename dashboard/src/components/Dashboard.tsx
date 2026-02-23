import { ArrowLeft, AlertTriangle, CheckCircle, AlertCircle, Info } from 'lucide-react'
import { AnalysisReport } from '../App'
import ScoreGauge from './ScoreGauge'
import IssuesList from './IssuesList'

interface Props {
  report: AnalysisReport
  onReset: () => void
}

export default function Dashboard({ report, onReset }: Props) {
  const { score, metadata, results } = report

  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-green-600'
    if (score >= 60) return 'text-yellow-600'
    return 'text-red-600'
  }

  const getScoreLabel = (score: number) => {
    if (score >= 80) return 'Excellent'
    if (score >= 60) return 'Needs Improvement'
    return 'Critical Issues'
  }

  return (
    <div className="space-y-6">
      {/* Back button */}
      <button
        onClick={onReset}
        className="flex items-center gap-2 text-white hover:text-purple-200 transition-colors"
      >
        <ArrowLeft className="w-5 h-5" />
        Load another report
      </button>

      {/* Header Card */}
      <div className="bg-white rounded-2xl shadow-2xl p-8">
        <div className="flex items-start justify-between mb-6">
          <div>
            <h1 className="text-3xl font-bold text-gray-800 mb-2">
              {metadata.project_name}
            </h1>
            <p className="text-gray-600">
              Analyzed: {new Date(metadata.analyzed_at).toLocaleString()}
            </p>
          </div>
          <div className="text-right">
            <div className={`text-5xl font-bold ${getScoreColor(score.overall)}`}>
              {score.overall}/100
            </div>
            <div className="text-lg text-gray-600 mt-1">
              {getScoreLabel(score.overall)}
            </div>
          </div>
        </div>

        {/* Score Gauge */}
        <ScoreGauge score={score.overall} />

        {/* Issue Summary */}
        <div className="grid grid-cols-4 gap-4 mt-8">
          <div className="bg-red-50 rounded-lg p-4 border-2 border-red-200">
            <div className="flex items-center gap-2 mb-2">
              <AlertTriangle className="w-5 h-5 text-red-600" />
              <span className="font-semibold text-red-900">Critical</span>
            </div>
            <div className="text-3xl font-bold text-red-600">{score.critical}</div>
          </div>

          <div className="bg-yellow-50 rounded-lg p-4 border-2 border-yellow-200">
            <div className="flex items-center gap-2 mb-2">
              <AlertCircle className="w-5 h-5 text-yellow-600" />
              <span className="font-semibold text-yellow-900">High</span>
            </div>
            <div className="text-3xl font-bold text-yellow-600">{score.high}</div>
          </div>

          <div className="bg-blue-50 rounded-lg p-4 border-2 border-blue-200">
            <div className="flex items-center gap-2 mb-2">
              <Info className="w-5 h-5 text-blue-600" />
              <span className="font-semibold text-blue-900">Medium</span>
            </div>
            <div className="text-3xl font-bold text-blue-600">{score.medium}</div>
          </div>

          <div className="bg-gray-50 rounded-lg p-4 border-2 border-gray-200">
            <div className="flex items-center gap-2 mb-2">
              <CheckCircle className="w-5 h-5 text-gray-600" />
              <span className="font-semibold text-gray-900">Low</span>
            </div>
            <div className="text-3xl font-bold text-gray-600">{score.low}</div>
          </div>
        </div>
      </div>

      {/* Issues by Category */}
      {Object.entries(results).map(([category, data]: [string, any]) => (
        <IssuesList
          key={category}
          category={category}
          summary={data.summary}
          issues={data.issues}
        />
      ))}
    </div>
  )
}
