'use client';

import { useState } from 'react';

interface ControlPanelProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  hourOfDay: number;
  setHourOfDay: (hour: number) => void;
  weatherCondition: string;
  setWeatherCondition: (weather: string) => void;
  onHourWeatherChange: (hour: number, weather: string) => void;
  coverageData: any;
}

export function ControlPanel({
  activeTab,
  setActiveTab,
  hourOfDay,
  setHourOfDay,
  weatherCondition,
  setWeatherCondition,
  onHourWeatherChange,
  coverageData
}: ControlPanelProps) {
  const [localHour, setLocalHour] = useState(hourOfDay);
  const [localWeather, setLocalWeather] = useState(weatherCondition);

  const tabs = [
    { id: 'coverage', label: 'Coverage Map', icon: '🗺️' },
    { id: 'placement', label: 'Placement Optimizer', icon: '🎯' },
    { id: 'simulation', label: 'Lives-Saved Simulator', icon: '📊' },
    { id: 'calibration', label: 'Calibration', icon: '🔧' },
    { id: 'reports', label: 'District Reports', icon: '📋' }
  ];

  return (
    <div className="flex flex-col border-b border-border bg-white">
      {/* Time & Weather Controls */}
      <div className="p-4 border-b border-border bg-surface">
        <h3 className="font-semibold text-text mb-3">Time &amp; Conditions</h3>

        <div className="space-y-4">
          <div>
            <label className="block text-sm text-textMuted mb-1">
              Hour of Day: {localHour}:00
            </label>
            <input
              type="range"
              min="0"
              max="23"
              value={localHour}
              onChange={(e) => setLocalHour(Number(e.target.value))}
              className="slider"
            />
            <div className="flex justify-between text-xs text-textMuted mt-1">
              <span>00:00</span>
              <span>06:00</span>
              <span>12:00</span>
              <span>18:00</span>
              <span>23:00</span>
            </div>
          </div>

          <div>
            <label className="block text-sm text-textMuted mb-1">Weather / Traffic</label>
            <select
              value={localWeather}
              onChange={(e) => setLocalWeather(e.target.value)}
              className="input"
            >
              <option value="clear">☀️ Clear / Normal</option>
              <option value="monsoon">🌧️ Monsoon</option>
              <option value="fog">🌫️ Fog</option>
              <option value="festival">🎪 Festival Traffic</option>
            </select>
          </div>

          <button
            onClick={() => onHourWeatherChange(localHour, localWeather)}
            className="btn-primary w-full"
          >
            Apply &amp; Recompute
          </button>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="border-b border-border">
        <nav className="flex overflow-x-auto" role="tablist">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              role="tab"
              aria-selected={activeTab === tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors whitespace-nowrap ${
                activeTab === tab.id
                  ? 'border-primary text-primary'
                  : 'border-transparent text-textMuted hover:text-text hover:bg-surface'
              }`}
            >
              {tab.icon} {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Coverage Summary */}
      {coverageData && activeTab === 'coverage' && (
        <div className="p-4 border-b border-border bg-surface">
          <h3 className="font-semibold text-text mb-3">Coverage Summary</h3>
          <div className="grid grid-cols-2 gap-3">
            <div className="card p-3 text-center">
              <div className="text-2xl font-bold text-coverageGood">
                {coverageData.covered_30min_pct.toFixed(1)}%
              </div>
              <div className="text-xs text-textMuted">&lt; 30 min</div>
            </div>
            <div className="card p-3 text-center">
              <div className="text-2xl font-bold text-coverageAcceptable">
                {coverageData.covered_60min_pct.toFixed(1)}%
              </div>
              <div className="text-xs text-textMuted">&le; 60 min</div>
            </div>
            <div className="card p-3 text-center">
              <div className="text-2xl font-bold text-coverageDesert">
                {coverageData.trauma_desert_pct.toFixed(1)}%
              </div>
              <div className="text-xs text-textMuted">&gt; 60 min</div>
            </div>
            <div className="card p-3 text-center">
              <div className="text-2xl font-bold text-text">
                {coverageData.total_km.toFixed(0)}
              </div>
              <div className="text-xs text-textMuted">Total km</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}