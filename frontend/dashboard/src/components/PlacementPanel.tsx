'use client';

import { useState } from 'react';

interface PlacementPanelProps {
  onRun: (params: any) => void;
  result: any;
  corridorId: string;
  existingAmbulances: number;
  existingNodes: number;
}

export function PlacementPanel({
  onRun,
  result,
  existingAmbulances,
  existingNodes
}: PlacementPanelProps) {
  const [ambulancesToAdd, setAmbulancesToAdd] = useState(3);
  const [nodesToAdd, setNodesToAdd] = useState(5);
  const [algorithm, setAlgorithm] = useState<'max-coverage' | 'p-median'>('max-coverage');
  const [hourOfDay, setHourOfDay] = useState(14);
  const [weatherCondition, setWeatherCondition] = useState<'clear' | 'monsoon' | 'fog' | 'festival'>('clear');
  const [running, setRunning] = useState(false);

  const handleRun = () => {
    setRunning(true);
    onRun({
      ambulances_to_add: ambulancesToAdd,
      first_aid_nodes_to_add: nodesToAdd,
      algorithm: algorithm,
      hour_of_day: hourOfDay,
      weather_condition: weatherCondition
    });
    setRunning(false);
  };

  return (
    <div className="space-y-4">
      <div className="card p-4">
        <h3 className="font-semibold text-text mb-3">Existing Assets</h3>
        <div className="grid grid-cols-2 gap-3">
          <div className="card p-3 text-center">
            <div className="text-2xl font-bold text-primary">{existingAmbulances}</div>
            <div className="text-xs text-textMuted">Ambulance Bases</div>
          </div>
          <div className="card p-3 text-center">
            <div className="text-2xl font-bold text-amber-600">{existingNodes}</div>
            <div className="text-xs text-textMuted">First-Aid Nodes</div>
          </div>
        </div>
      </div>

      <div className="card p-4">
        <h3 className="font-semibold text-text mb-3">New Resources to Add</h3>
        <div className="space-y-4">
          <div>
            <label className="block text-sm text-textMuted mb-1">
              Ambulances: {ambulancesToAdd}
            </label>
            <input
              type="range"
              min="0"
              max="10"
              value={ambulancesToAdd}
              onChange={(e) => setAmbulancesToAdd(Number(e.target.value))}
              className="slider"
            />
          </div>
          <div>
            <label className="block text-sm text-textMuted mb-1">
              First-Aid Nodes: {nodesToAdd}
            </label>
            <input
              type="range"
              min="0"
              max="15"
              value={nodesToAdd}
              onChange={(e) => setNodesToAdd(Number(e.target.value))}
              className="slider"
            />
          </div>
          <div>
            <label className="block text-sm text-textMuted mb-1">Algorithm</label>
            <select
              value={algorithm}
              onChange={(e) => setAlgorithm(e.target.value as any)}
              className="input"
            >
              <option value="max-coverage">Max Coverage (greedy)</option>
              <option value="p-median">P-Median (min avg distance)</option>
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm text-textMuted mb-1">Hour</label>
              <select
                value={hourOfDay}
                onChange={(e) => setHourOfDay(Number(e.target.value))}
                className="input"
              >
                {[0, 6, 8, 12, 14, 17, 20, 22].map(h => (
                  <option key={h} value={h}>{h}:00</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm text-textMuted mb-1">Weather</label>
              <select
                value={weatherCondition}
                onChange={(e) => setWeatherCondition(e.target.value as any)}
                className="input"
              >
                <option value="clear">Clear</option>
                <option value="monsoon">Monsoon</option>
                <option value="fog">Fog</option>
                <option value="festival">Festival</option>
              </select>
            </div>
          </div>
          <button
            onClick={handleRun}
            disabled={running || (ambulancesToAdd === 0 && nodesToAdd === 0)}
            className="btn-primary w-full disabled:opacity-50"
          >
            {running ? 'Running...' : 'Run Optimizer'}
          </button>
        </div>
      </div>

      {result && result.status === 'completed' && (
        <div className="card p-4 border-l-4 border-success">
          <h3 className="font-semibold text-text mb-3">Results</h3>
          <div className="grid grid-cols-2 gap-3 mb-3">
            <div className="card p-3 text-center">
              <div className="text-2xl font-bold text-text">{result.coverage_before_pct?.toFixed(1) || '?'}%</div>
              <div className="text-xs text-textMuted">Coverage Before</div>
            </div>
            <div className="card p-3 text-center">
              <div className="text-2xl font-bold text-success">{result.coverage_after_pct?.toFixed(1) || '?'}%</div>
              <div className="text-xs text-textMuted">Coverage After</div>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3 mb-3">
            <div className="card p-3 text-center">
              <div className="text-lg font-bold">{result.km_covered_before?.toFixed(1) || '?'} km</div>
              <div className="text-xs text-textMuted">Km Covered Before</div>
            </div>
            <div className="card p-3 text-center">
              <div className="text-lg font-bold text-success">{result.km_covered_after?.toFixed(1) || '?'} km</div>
              <div className="text-xs text-textMuted">Km Covered After</div>
            </div>
          </div>
          <div className="text-sm text-textMuted">
            +{result.proposed_ambulance_bases?.length || 0} ambulance bases, +{result.proposed_first_aid_nodes?.length || 0} first-aid nodes suggested
          </div>
        </div>
      )}
    </div>
  );
}