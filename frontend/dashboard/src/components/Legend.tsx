'use client';

import { useEffect, useRef } from 'react';
import maplibregl from 'maplibre-gl';

interface LegendProps {
  coverageData: any;
  traumaDeserts: any[];
  hospitals: any[];
  firstAidNodes: any[];
  ambulanceBases: any[];
}

export function Legend({
  coverageData,
  traumaDeserts,
  hospitals,
  firstAidNodes,
  ambulanceBases
}: LegendProps) {
  const legendRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!legendRef.current) return;

    // Add custom maplibre icons
    const map = (window as any).mapInstance;
    if (!map) return;

    // We can't easily add custom icons in this setup, so we'll use HTML legend
  }, []);

  return (
    <div
      ref={legendRef}
      className="absolute bottom-4 left-4 z-10 card p-3 max-w-xs"
      style={{ minWidth: '200px' }}
    >
      <h4 className="font-semibold text-text mb-2">Map Legend</h4>

      {/* Coverage Bands */}
      <div className="space-y-2 mb-3">
        <div className="legend-item">
          <div className="legend-color" style={{ backgroundColor: '#008000' }}></div>
          <span>&lt; 30 min to trauma hospital</span>
        </div>
        <div className="legend-item">
          <div className="legend-color" style={{ backgroundColor: '#FF8C00' }}></div>
          <span>30–60 min to trauma hospital</span>
        </div>
        <div className="legend-item">
          <div className="legend-color" style={{ backgroundColor: '#CC0000' }}></div>
          <span>&gt; 60 min (Trauma Desert)</span>
        </div>
      </div>

      <div className="border-t border-border pt-3 space-y-1 text-xs">
        <div className="legend-item">
          <span className="w-4 h-4 rounded-full bg-red-500 border-2 border-white flex items-center justify-center" style={{ fontSize: '8px' }}>H</span>
          <span>Trauma Hospital {hospitals.filter(h => h.is_simulated).length > 0 && '(some simulated)'}</span>
        </div>
        <div className="legend-item">
          <span className="w-4 h-4 rounded-full bg-amber-500 border-2 border-white flex items-center justify-center" style={{ fontSize: '8px' }}>⛑</span>
          <span>First-Aid Node (Dhaba/Pump/Toll) {firstAidNodes.filter(n => n.is_simulated).length > 0 && '(some simulated)'}</span>
        </div>
        <div className="legend-item">
          <span className="w-4 h-4 rounded-full bg-blue-500 border-2 border-white flex items-center justify-center" style={{ fontSize: '8px' }}>🚑</span>
          <span>Ambulance Base {ambulanceBases.filter(b => b.is_simulated).length > 0 && '(some simulated)'}</span>
        </div>
        <div className="legend-item">
          <span className="w-4 h-4 border-2 border-black rounded"></span>
          <span>NH-32 Corridor</span>
        </div>
      </div>

      {coverageData && (
        <div className="border-t border-border pt-3 mt-2 text-xs">
          <div className="flex justify-between">
            <span className="text-textMuted">Total Corridor</span>
            <span className="font-medium">{coverageData.total_km.toFixed(0)} km</span>
          </div>
          <div className="flex justify-between text-coverageGood">
            <span>&lt; 30 min</span>
            <span className="font-medium">{coverageData.covered_30min_pct.toFixed(1)}%</span>
          </div>
          <div className="flex justify-between text-coverageAcceptable">
            <span>30–60 min</span>
            <span className="font-medium">{coverageData.covered_60min_pct.toFixed(1)}%</span>
          </div>
          <div className="flex justify-between text-coverageDesert">
            <span>&gt; 60 min (Desert)</span>
            <span className="font-medium">{coverageData.trauma_desert_pct.toFixed(1)}%</span>
          </div>
        </div>
      )}
    </div>
  );
}