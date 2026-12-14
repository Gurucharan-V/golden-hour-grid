'use client';

import { useState } from 'react';

interface DistrictReportPanelProps {
  onGenerate: () => Promise<any[]>;
  corridorId: string;
}

const gradeColors: Record<string, string> = {
  'A': '#008000',
  'B': '#00A000',
  'C': '#FF8C00',
  'D': '#FF8C00',
  'F': '#CC0000'
};

export function DistrictReportPanel({ onGenerate, corridorId }: DistrictReportPanelProps) {
  const [reports, setReports] = useState<any[]>([]);
  const [generating, setGenerating] = useState(false);

  const handleGenerate = async () => {
    setGenerating(true);
    const result = await onGenerate();
    setReports(result);
    setGenerating(false);
  };

  return (
    <div className="space-y-4">
      <div className="card p-4">
        <h3 className="font-semibold text-text mb-3">District Report Cards</h3>
        <p className="text-sm text-textMuted mb-4">
          Shareable public scorecards showing trauma-desert km per district along the corridor.
        </p>
        <button
          onClick={handleGenerate}
          disabled={generating}
          className="btn-primary w-full disabled:opacity-50"
        >
          {generating ? 'Generating...' : 'Generate Report Cards'}
        </button>
      </div>

      {reports.length > 0 && (
        <div className="space-y-3">
          {reports.map((report: any) => (
            <div
              key={report.id}
              className="card p-4"
              style={{ borderLeft: `4px solid ${gradeColors[report.grade] || '#000000'}` }}
            >
              <div className="flex justify-between items-start">
                <div>
                  <div className="font-semibold text-text">{report.district_name || report.district}</div>
                  <div className="text-sm text-textMuted">Tamil Nadu</div>
                </div>
                <div className="text-right">
                  <div
                    className="inline-flex items-center justify-center w-8 h-8 rounded-full font-bold text-white text-lg"
                    style={{ backgroundColor: gradeColors[report.grade] || '#000000' }}
                  >
                    {report.grade}
                  </div>
                  <div className="text-xs text-textMuted mt-1">Grade</div>
                </div>
              </div>

              <div className="grid grid-cols-4 gap-3 mt-3 text-sm">
                <div className="card p-2 text-center">
                  <div className="font-bold text-text">{(report.total_corridor_km ?? report.total_km ?? 0).toFixed(1)}</div>
                  <div className="text-xs text-textMuted">Total km</div>
                </div>
                <div className="card p-2 text-center">
                  <div className="font-bold text-danger">{(report.trauma_desert_km ?? report.desert_km ?? 0).toFixed(1)}</div>
                  <div className="text-xs text-textMuted">Desert km</div>
                </div>
                <div className="card p-2 text-center">
                  <div className="font-bold text-text">{(report.trauma_desert_pct ?? report.desert_pct ?? 0).toFixed(1)}%</div>
                  <div className="text-xs text-textMuted">Desert %</div>
                </div>
                <div className="card p-2 text-center">
                  <div className="font-bold text-success">{(report.coverage_60min_pct ?? 0).toFixed(1)}%</div>
                  <div className="text-xs text-textMuted">≤60 min</div>
                </div>
              </div>

              <div className="flex justify-between text-xs text-textMuted mt-2">
                <span>Crash density: {(report.crash_density_weighted ?? report.weighted_crash_density)?.toFixed(4) || 'N/A'}</span>
                <span>Generated: {new Date(report.generated_at).toLocaleString()}</span>
              </div>
            </div>
          ))}

          <div className="card p-3 bg-surface">
            <p className="text-sm text-textMuted">
              <strong>Copy for sharing:</strong> These report cards can be exported as images or PDF
              for public release and inter-district comparison.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}