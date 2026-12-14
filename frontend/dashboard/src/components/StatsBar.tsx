'use client';

interface StatsBarProps {
  coverageData: any;
}

export function StatsBar({ coverageData }: StatsBarProps) {
  if (!coverageData) return null;

  return (
    <div className="flex items-center gap-4 text-sm">
      <div className="flex items-center gap-1">
        <span className="w-2 h-2 rounded-full" style={{ backgroundColor: '#008000' }}></span>
        <span className="text-textMuted">&lt;30m</span>
        <span className="font-semibold text-coverageGood">{coverageData.covered_30min_pct.toFixed(1)}%</span>
      </div>
      <div className="flex items-center gap-1">
        <span className="w-2 h-2 rounded-full" style={{ backgroundColor: '#FF8C00' }}></span>
        <span className="text-textMuted">30-60m</span>
        <span className="font-semibold text-coverageAcceptable">{coverageData.covered_60min_pct.toFixed(1)}%</span>
      </div>
      <div className="flex items-center gap-1">
        <span className="w-2 h-2 rounded-full" style={{ backgroundColor: '#CC0000' }}></span>
        <span className="text-textMuted">&gt;60m</span>
        <span className="font-semibold text-coverageDesert">{coverageData.trauma_desert_pct.toFixed(1)}%</span>
      </div>
      <div className="w-px h-6 bg-border mx-1"></div>
      <div className="text-xs text-textMuted">
        {coverageData.total_km.toFixed(0)} km total
      </div>
    </div>
  );
}