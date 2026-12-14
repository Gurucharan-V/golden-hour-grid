'use client';

import { useState } from 'react';

interface CalibrationPanelProps {
  onRun: () => Promise<any>;
  corridorId: string;
}

export function CalibrationPanel({ onRun, corridorId }: CalibrationPanelProps) {
  const [result, setResult] = useState<any>(null);
  const [running, setRunning] = useState(false);

  const handleRun = async () => {
    setRunning(true);
    const res = await onRun();
    setResult(res);
    setRunning(false);
  };

  return (
    <div className="space-y-4">
      <div className="card p-4">
        <h3 className="font-semibold text-text mb-3">Calibration Analysis</h3>
        <p className="text-sm text-textMuted mb-4">
          Compares estimated drive times from the grid with actual response times from scan logs.
          Stretches where actual &gt; estimated by 5+ min are flagged as priority deserts.
        </p>
        <button
          onClick={handleRun}
          disabled={running}
          className="btn-primary w-full disabled:opacity-50"
        >
          {running ? 'Analyzing...' : 'Run Calibration'}
        </button>
      </div>

      {result && (
        <div className="card p-4">
          <h3 className="font-semibold text-text mb-3">Results</h3>
          <div className="grid grid-cols-2 gap-3 mb-4">
            <div className="card p-3 text-center">
              <div className="text-2xl font-bold text-text">{result.total_points || 0}</div>
              <div className="text-xs text-textMuted">Calibration Points</div>
            </div>
            <div className="card p-3 text-center">
              <div className="text-2xl font-bold text-text">{result.avg_error_minutes?.toFixed(1) || '0'} min</div>
              <div className="text-xs text-textMuted">Avg Error</div>
            </div>
            <div className="card p-3 text-center">
              <div className="text-2xl font-bold text-text">{result.max_error_minutes?.toFixed(1) || '0'} min</div>
              <div className="text-xs text-textMuted">Max Error</div>
            </div>
            <div className="card p-3 text-center">
              <div className="text-2xl font-bold text-text capitalize">{result.bias_direction || 'none'}</div>
              <div className="text-xs text-textMuted">Bias Direction</div>
            </div>
          </div>

          {result.flagged_stretches && result.flagged_stretches.length > 0 && (
            <div className="border-t border-border pt-3">
              <h4 className="font-medium text-danger mb-2">Flagged Priority Deserts (Actual &gt; Estimated by 5+ min)</h4>
              <div className="space-y-2 max-h-40 overflow-y-auto">
                {result.flagged_stretches.map((stretch: any, i: number) => (
                  <div key={i} className="card p-2 border-l-4 border-danger">
                    <div className="flex justify-between text-sm">
                      <span>Hospital: {stretch.hospital_id?.slice(0, 8)}...</span>
                      <span className="text-danger">+{stretch.error.toFixed(1)} min</span>
                    </div>
                    <div className="text-xs text-textMuted">
                      Hour: {stretch.hour} | Samples: {stretch.sample_count}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {result.by_hour && Object.keys(result.by_hour).length > 0 && (
            <details className="mt-4">
              <summary className="text-sm text-textMuted cursor-pointer">Error by Hour of Day</summary>
              <div className="mt-2 p-3 bg-surface rounded text-xs">
                {Object.entries(result.by_hour).map(([hour, error]) => (
                  <div key={hour} className="flex justify-between">
                    <span>{hour}:00</span>
                    <span className={Number(error) > 0 ? 'text-danger' : 'text-success'}>
                      {Number(error) > 0 ? '+' : ''}{Number(error).toFixed(1)} min
                    </span>
                  </div>
                ))}
              </div>
            </details>
          )}
        </div>
      )}
    </div>
  );
}