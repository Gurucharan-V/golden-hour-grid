'use client';

import { useState } from 'react';

interface SimulationPanelProps {
  onRun: (params: any) => void;
  result: any;
  placementResult: any;
}

export function SimulationPanel({
  onRun,
  result,
  placementResult
}: SimulationPanelProps) {
  const [iterations, setIterations] = useState(5000);
  const [crashRate, setCrashRate] = useState(0.5);
  const [fatalityWithout, setFatalityWithout] = useState(0.15);
  const [fatalityWith, setFatalityWith] = useState(0.05);
  const [threshold, setThreshold] = useState(60);
  const [running, setRunning] = useState(false);

  const handleRun = () => {
    setRunning(true);
    onRun({
      num_iterations: iterations,
      crash_rate_per_km_per_year: crashRate,
      fatality_rate_without_trauma_care: fatalityWithout,
      fatality_rate_with_trauma_care: fatalityWith,
      response_time_threshold_minutes: threshold,
      placement_run_id: placementResult?.id
    });
    setRunning(false);
  };

  return (
    <div className="space-y-4">
      <div className="card p-4">
        <h3 className="font-semibold text-text mb-3">Simulation Parameters</h3>
        <div className="space-y-4">
          <div>
            <label className="block text-sm text-textMuted mb-1">
              Iterations: {iterations.toLocaleString()}
            </label>
            <input
              type="range"
              min="1000"
              max="50000"
              step="1000"
              value={iterations}
              onChange={(e) => setIterations(Number(e.target.value))}
              className="slider"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm text-textMuted mb-1">
                Crash Rate /km/year: {crashRate}
              </label>
              <input
                type="range"
                min="0.1"
                max="2.0"
                step="0.1"
                value={crashRate}
                onChange={(e) => setCrashRate(Number(e.target.value))}
                className="slider"
              />
            </div>
            <div>
              <label className="block text-sm text-textMuted mb-1">
                Threshold (min): {threshold}
              </label>
              <input
                type="range"
                min="30"
                max="120"
                step="5"
                value={threshold}
                onChange={(e) => setThreshold(Number(e.target.value))}
                className="slider"
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm text-textMuted mb-1">
                Fatality Without Care: {(fatalityWithout * 100).toFixed(1)}%
              </label>
              <input
                type="range"
                min="0.05"
                max="0.30"
                step="0.01"
                value={fatalityWithout}
                onChange={(e) => setFatalityWithout(Number(e.target.value))}
                className="slider"
              />
            </div>
            <div>
              <label className="block text-sm text-textMuted mb-1">
                Fatality With Care: {(fatalityWith * 100).toFixed(1)}%
              </label>
              <input
                type="range"
                min="0.01"
                max="0.15"
                step="0.01"
                value={fatalityWith}
                onChange={(e) => setFatalityWith(Number(e.target.value))}
                className="slider"
              />
            </div>
          </div>
          <button
            onClick={handleRun}
            disabled={running}
            className="btn-primary w-full disabled:opacity-50"
          >
            {running ? 'Running Monte Carlo...' : 'Run Simulation'}
          </button>
        </div>
      </div>

      {result && result.status === 'completed' && result.results && (
        <div className="card p-4 border-l-4 border-primary">
          <h3 className="font-semibold text-text mb-3">Results (Monte Carlo)</h3>
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div className="card p-3">
                <div className="text-sm text-textMuted">Deaths/Year (Current)</div>
                <div className="text-2xl font-bold text-danger">
                  {result.results.deaths_existing_mean?.toFixed(1) || '?'}
                </div>
                <div className="text-xs text-textMuted">
                  95% CI: [{result.results.deaths_existing_ci95?.[0]?.toFixed(1) || '?'}–{result.results.deaths_existing_ci95?.[1]?.toFixed(1) || '?'}]
                </div>
              </div>
              <div className="card p-3">
                <div className="text-sm text-textMuted">Deaths/Year (Proposed)</div>
                <div className="text-2xl font-bold text-success">
                  {result.results.deaths_proposed_mean?.toFixed(1) || '?'}
                </div>
                <div className="text-xs text-textMuted">
                  95% CI: [{result.results.deaths_proposed_ci95?.[0]?.toFixed(1) || '?'}–{result.results.deaths_proposed_ci95?.[1]?.toFixed(1) || '?'}]
                </div>
              </div>
            </div>
            <div className="card p-3 bg-green-50 border border-green-200">
              <div className="text-sm text-textMuted">Estimated Lives Saved / Year</div>
              <div className="text-3xl font-bold text-success">
                {result.results.lives_saved_mean?.toFixed(1) || '?'}
              </div>
              <div className="text-xs text-textMuted">
                95% CI: [{result.results.lives_saved_ci95?.[0]?.toFixed(1) || '?'}–{result.results.lives_saved_ci95?.[1]?.toFixed(1) || '?'}]
                | Improvement: {result.results.pct_improvement?.toFixed(1) || '?'}%
              </div>
            </div>
          </div>

          {/* Assumptions Display */}
          <details className="mt-4">
            <summary className="text-sm text-textMuted cursor-pointer">Show All Assumptions (Required)</summary>
            <div className="mt-2 p-3 bg-surface rounded text-xs text-textMuted space-y-1">
              {result.assumptions && Object.entries(result.assumptions).map(([key, value]) => (
                <div key={key} className="flex justify-between">
                  <span className="font-medium">{key}:</span>
                  <span>{typeof value === 'object' ? JSON.stringify(value) : String(value ?? '')}</span>
                </div>
              ))}
            </div>
          </details>
        </div>
      )}
    </div>
  );
}