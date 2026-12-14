'use client';

import { useEffect, useRef, useState } from 'react';
import maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import { CoverageMap } from '@/components/CoverageMap';
import { ControlPanel } from '@/components/ControlPanel';
import { Legend } from '@/components/Legend';
import { StatsBar } from '@/components/StatsBar';
import { PlacementPanel } from '@/components/PlacementPanel';
import { SimulationPanel } from '@/components/SimulationPanel';
import { CalibrationPanel } from '@/components/CalibrationPanel';
import { DistrictReportPanel } from '@/components/DistrictReportPanel';

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? '';
const CORRIDOR_ID = 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11';

export default function Dashboard() {
  const [map, setMap] = useState<maplibregl.Map | null>(null);
  const [coverageData, setCoverageData] = useState<any>(null);
  const [traumaDeserts, setTraumaDeserts] = useState<any[]>([]);
  const [hospitals, setHospitals] = useState<any[]>([]);
  const [firstAidNodes, setFirstAidNodes] = useState<any[]>([]);
  const [ambulanceBases, setAmbulanceBases] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'coverage' | 'placement' | 'simulation' | 'calibration' | 'reports'>('coverage');
  const [hourOfDay, setHourOfDay] = useState(14);
  const [weatherCondition, setWeatherCondition] = useState<'clear' | 'monsoon' | 'fog' | 'festival'>('clear');
  const [placementResult, setPlacementResult] = useState<any>(null);
  const [simulationResult, setSimulationResult] = useState<any>(null);

  const mapContainerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!mapContainerRef.current) return;

    const newMap = new maplibregl.Map({
      container: mapContainerRef.current,
      style: {
        version: 8,
        sources: {
          'osm': {
            type: 'raster',
            tiles: ['https://a.tile.openstreetmap.org/{z}/{x}/{y}.png'],
            tileSize: 256,
            attribution: '© OpenStreetMap contributors'
          }
        },
        layers: [
          {
            id: 'osm',
            type: 'raster',
            source: 'osm',
            minzoom: 0,
            maxzoom: 19
          }
        ]
      },
      center: [79.5, 11.9],
      zoom: 8,
      attributionControl: false
    });

    newMap.addControl(new maplibregl.NavigationControl(), 'top-right');
    newMap.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-right');

    newMap.on('load', () => {
      setMap(newMap);
    });

    return () => {
      setMap(null);
      newMap.remove();
    };
  }, []);

  useEffect(() => {
    fetchInitialData();
  }, []);

  const fetchInitialData = async () => {
    setLoading(true);
    try {
      const [coverageRes, desertsRes, hospitalsRes, nodesRes, basesRes] = await Promise.all([
        fetch(`${API_URL}/api/v1/grid/${CORRIDOR_ID}/coverage?hour_of_day=${hourOfDay}&weather_condition=${weatherCondition}`),
        fetch(`${API_URL}/api/v1/grid/${CORRIDOR_ID}/trauma-deserts`),
        fetch(`${API_URL}/api/v1/hospitals?trauma_capable=true`),
        fetch(`${API_URL}/api/v1/first-aid-nodes?is_active=true`),
        fetch(`${API_URL}/api/v1/ambulance-bases?is_active=true`)
      ]);

      const [coverage, deserts, hospitalsData, nodesData, basesData] = await Promise.all([
        coverageRes.json(),
        desertsRes.json(),
        hospitalsRes.json(),
        nodesRes.json(),
        basesRes.json()
      ]);

      setCoverageData(coverage);
      setTraumaDeserts(deserts.stretches || []);
      setHospitals(hospitalsData.hospitals || []);
      setFirstAidNodes(nodesData.first_aid_nodes || []);
      setAmbulanceBases(basesData.ambulance_bases || []);
    } catch (error) {
      console.error('Failed to fetch initial data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleHourWeatherChange = async (newHour: number, newWeather: string) => {
    setHourOfDay(newHour);
    setWeatherCondition(newWeather as any);
    try {
      const [coverageRes, desertsRes] = await Promise.all([
        fetch(`${API_URL}/api/v1/grid/${CORRIDOR_ID}/coverage?hour_of_day=${newHour}&weather_condition=${newWeather}`),
        fetch(`${API_URL}/api/v1/grid/${CORRIDOR_ID}/trauma-deserts`)
      ]);
      const [coverage, deserts] = await Promise.all([coverageRes.json(), desertsRes.json()]);
      setCoverageData(coverage);
      setTraumaDeserts(deserts.stretches || []);
    } catch (error) {
      console.error('Failed to update coverage:', error);
    }
  };

  const handlePlacementRun = async (params: any) => {
    try {
      const res = await fetch(`${API_URL}/api/v1/placement/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          corridor_id: CORRIDOR_ID,
          name: `Placement ${new Date().toLocaleTimeString()}`,
          ...params
        })
      });
      const run = await res.json();

      // Poll for completion
      let status = 'running';
      while (status === 'running') {
        await new Promise(r => setTimeout(r, 2000));
        const statusRes = await fetch(`${API_URL}/api/v1/placement/${run.id}`);
        const statusData = await statusRes.json();
        status = statusData.status;
        if (status === 'completed') {
          setPlacementResult(statusData);
          // Refresh coverage
          fetchInitialData();
          break;
        }
      }
    } catch (error) {
      console.error('Placement failed:', error);
    }
  };

  const handleSimulationRun = async (params: any) => {
    try {
      const res = await fetch(`${API_URL}/api/v1/simulation/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          corridor_id: CORRIDOR_ID,
          name: `Simulation ${new Date().toLocaleTimeString()}`,
          ...params
        })
      });
      const run = await res.json();

      let status = 'running';
      while (status === 'running') {
        await new Promise(r => setTimeout(r, 3000));
        const statusRes = await fetch(`${API_URL}/api/v1/simulation/${run.id}`);
        const statusData = await statusRes.json();
        status = statusData.status;
        if (status === 'completed') {
          setSimulationResult(statusData);
          break;
        }
      }
    } catch (error) {
      console.error('Simulation failed:', error);
    }
  };

  const handleCalibrationRun = async () => {
    try {
      const res = await fetch(`${API_URL}/api/v1/calibration/${CORRIDOR_ID}/run`, {
        method: 'POST'
      });
      const result = await res.json();
      return result;
    } catch (error) {
      console.error('Calibration failed:', error);
      return null;
    }
  };

  const handleGenerateReports = async () => {
    try {
      const res = await fetch(`${API_URL}/api/v1/district-reports/${CORRIDOR_ID}/generate`, {
        method: 'POST'
      });
      const result = await res.json();
      return result.district_reports || [];
    } catch (error) {
      console.error('Report generation failed:', error);
      return [];
    }
  };

  return (
    <div className="flex h-screen bg-background relative">
      {loading && (
        <div className="absolute inset-0 z-50 flex items-center justify-center bg-background/80 backdrop-blur-sm">
          <div className="spinner w-12 h-12"></div>
        </div>
      )}
      {/* Map Panel */}
      <div className="flex-1 relative min-w-0">
        <div ref={mapContainerRef} className="w-full h-full" />
        <CoverageMap
          map={map}
          coverageData={coverageData}
          traumaDeserts={traumaDeserts}
          hospitals={hospitals}
          firstAidNodes={firstAidNodes}
          ambulanceBases={ambulanceBases}
        />

        {/* Map Legend Overlay */}
        <Legend
          coverageData={coverageData}
          traumaDeserts={traumaDeserts}
          hospitals={hospitals}
          firstAidNodes={firstAidNodes}
          ambulanceBases={ambulanceBases}
        />

        {/* Top Info Bar */}
        <div className="absolute top-4 left-4 right-4 z-10 flex justify-between">
          <div className="card px-4 py-3 max-w-md">
            <h1 className="text-xl font-bold text-text">Golden Hour Grid</h1>
            <p className="text-sm text-textMuted">NH-32 Chennai → Tiruchirappalli | PanIIT x CoERS IIT Madras 2027</p>
          </div>
          <div className="card px-4 py-3 flex items-center gap-4">
            <StatsBar coverageData={coverageData} />
          </div>
        </div>
      </div>

      {/* Control Sidebar */}
      <div className="w-96 border-l border-border bg-white flex flex-col overflow-y-auto">
        <ControlPanel
          activeTab={activeTab}
          setActiveTab={(tab) => setActiveTab(tab as any)}
          hourOfDay={hourOfDay}
          setHourOfDay={setHourOfDay}
          weatherCondition={weatherCondition}
          setWeatherCondition={(weather) => setWeatherCondition(weather as any)}
          onHourWeatherChange={handleHourWeatherChange}
          coverageData={coverageData}
        />

        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {activeTab === 'coverage' && (
            <div className="space-y-4">
              <h3 className="font-semibold text-text">Trauma Desert Stretches</h3>
              <div className="space-y-2 max-h-60 overflow-y-auto">
                {traumaDeserts.slice(0, 10).map((stretch: any, i: number) => (
                  <div key={i} className="card p-3 border-l-4 border-danger">
                    <div className="flex justify-between text-sm">
                      <span>KM {stretch.km_start.toFixed(1)} – {stretch.km_end.toFixed(1)}</span>
                      <span className="font-medium text-danger">{stretch.length_km.toFixed(1)} km</span>
                    </div>
                    <div className="flex justify-between text-xs text-textMuted mt-1">
                      <span>Priority: {stretch.priority_score.toFixed(2)}</span>
                      <span>AADT: {stretch.traffic_exposure_aadt?.toLocaleString() || 'N/A'}</span>
                      <span>Crash: {stretch.crash_density_score?.toFixed(2) || 'N/A'}</span>
                      <span>{stretch.mobile_coverage_quality || 'unknown'}</span>
                    </div>
                  </div>
                ))}
              </div>
              {traumaDeserts.length > 10 && (
                <p className="text-sm text-textMuted">+ {traumaDeserts.length - 10} more stretches...</p>
              )}
            </div>
          )}

          {activeTab === 'placement' && (
            <PlacementPanel
              onRun={handlePlacementRun}
              result={placementResult}
              corridorId={CORRIDOR_ID}
              existingAmbulances={ambulanceBases.length}
              existingNodes={firstAidNodes.length}
            />
          )}

          {activeTab === 'simulation' && (
            <SimulationPanel
              onRun={handleSimulationRun}
              result={simulationResult}
              placementResult={placementResult}
            />
          )}

          {activeTab === 'calibration' && (
            <CalibrationPanel
              onRun={handleCalibrationRun}
              corridorId={CORRIDOR_ID}
            />
          )}

          {activeTab === 'reports' && (
            <DistrictReportPanel
              onGenerate={handleGenerateReports}
              corridorId={CORRIDOR_ID}
            />
          )}
        </div>

        {/* Data Source Disclaimer */}
        <div className="p-4 border-t border-border bg-surface text-xs text-textMuted">
          <p className="font-medium mb-1">Data Sources &amp; Limitations</p>
          <ul className="space-y-1 list-disc list-inside">
            <li>Hospitals: MoHFW, PM-JAY, data.gov.in (some simulated)</li>
            <li>First-aid nodes: OSM, NHAI (some simulated)</li>
            <li>Ambulance bases: GVK EMRI 108, NHAI (some simulated)</li>
            <li>Crash density: MoRTH aggregates (simulated for prototype)</li>
            <li>Traffic: NHAI counts / AADT estimates</li>
            <li>Mobile coverage: OpenCellID / simulated</li>
            <li>Routing: OSRM on OSM Tamil Nadu extract</li>
            <li><strong>All simulated data labeled on screen</strong></li>
          </ul>
        </div>
      </div>
    </div>
  );
}