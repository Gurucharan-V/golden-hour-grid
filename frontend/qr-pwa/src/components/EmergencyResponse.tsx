'use client';

import { useState } from 'react';

interface EmergencyResponseProps {
  data: any;
  texts: any;
  language: 'en' | 'ta' | 'hi';
  onFirstAidClick: () => void;
  onEmergencyCardClick: () => void;
}

export function EmergencyResponse({ data, texts, language, onFirstAidClick, onEmergencyCardClick }: EmergencyResponseProps) {
  const hosp = data.recommended_hospital;
  const node = data.recommended_first_aid_node;
  const [calling, setCalling] = useState<'108' | '112' | null>(null);

  const handleCall = (number: '108' | '112') => {
    setCalling(number);
    // In a real app, this would initiate a phone call
    // window.location.href = `tel:${number}`;
    alert(`Calling ${number}... (Demo: In production this would initiate a phone call with location sharing)`);
    setTimeout(() => setCalling(null), 1000);
  };

  return (
    <div className="space-y-4">
      {/* Hospital Card */}
      <div className="card p-4 border-l-4 border-danger">
        <div className="flex items-start justify-between mb-2">
          <h3 className="font-semibold text-text">{texts.hospital}</h3>
          <span className="badge badge-danger">Trauma Capable</span>
        </div>
        {hosp && (
          <div className="space-y-2">
            <p className="font-medium text-lg text-text">{hosp.name}</p>
            {hosp.address && <p className="text-sm text-textMuted">📍 {hosp.address}</p>}
            {hosp.phone && <p className="text-sm text-textMuted">📞 {hosp.phone}</p>}
            <div className="flex flex-wrap gap-2 text-sm">
              <span className="badge badge-danger">🚗 {hosp.drive_time_minutes?.toFixed(0) || '?'} min</span>
              <span className="badge badge-warning">{hosp.distance_km?.toFixed(1) || '?'} km</span>
              <span className="badge {hosp.has_blood_bank ? 'badge-success' : 'badge-danger'}">
                🩸 {hosp.has_blood_bank ? 'Blood Bank' : 'No Blood Bank'}
              </span>
              <span className="badge {hosp.has_ct_scan ? 'badge-success' : 'badge-danger'}">
                🏥 {hosp.has_ct_scan ? 'CT Scan' : 'No CT'}
              </span>
              <span className="badge badge-info">{hosp.trauma_level || 'Trauma'}</span>
            </div>
            {hosp.is_simulated && (
              <p className="text-xs text-textMuted italic">⚠️ Simulated data - verify before use</p>
            )}
          </div>
        )}
      </div>

      {/* First Aid Node Card */}
      <div className="card p-4 border-l-4 border-warning">
        <h3 className="font-semibold text-text mb-2">{texts.firstAid}</h3>
        {node && (
          <div className="space-y-2">
            <p className="font-medium text-text">{node.name}</p>
            <p className="text-sm text-textMuted">Type: {node.node_type || 'First Aid'}</p>
            {node.address && <p className="text-sm text-textMuted">📍 {node.address}</p>}
            {node.phone && <p className="text-sm text-textMuted">📞 {node.phone}</p>}
            <div className="flex flex-wrap gap-2 text-sm">
              <span className="badge badge-warning">🚗 {node.drive_time_minutes?.toFixed(0) || '?'} min</span>
              <span className="badge {node.has_first_aid_kit ? 'badge-success' : 'badge-danger'}">
                ⛑ {node.has_first_aid_kit ? 'First Aid Kit' : 'No Kit'}
              </span>
              <span className="badge {node.has_trained_staff ? 'badge-success' : 'badge-danger'}">
                👨‍⚕️ {node.has_trained_staff ? 'Trained Staff' : 'No Staff'}
              </span>
            </div>
            {node.operating_hours && (
              <p className="text-xs text-textMuted">Hours: {node.operating_hours}</p>
            )}
            {node.is_simulated && (
              <p className="text-xs text-textMuted italic">⚠️ Simulated data</p>
            )}
          </div>
        )}
      </div>

      {/* ETA Cards */}
      <div className="grid grid-cols-2 gap-3">
        <div className="card p-4 text-center">
          <div className="text-3xl font-bold text-primary">{data.estimated_ambulance_arrival_minutes?.toFixed(0) || '?'}</div>
          <div className="text-xs text-textMuted">{texts.ambulanceETA}</div>
        </div>
        <div className="card p-4 text-center">
          <div className="text-3xl font-bold text-primary">{data.estimated_hospital_arrival_minutes?.toFixed(0) || '?'}</div>
          <div className="text-xs text-textMuted">{texts.hospitalETA}</div>
        </div>
      </div>

      {/* Emergency Call Buttons */}
      <div className="card p-4">
        <h3 className="font-semibold text-text mb-3">{texts.callEmergency}</h3>
        <div className="grid grid-cols-2 gap-3">
          <button
            onClick={() => handleCall('108')}
            disabled={calling !== null}
            className="emergency-button bg-danger text-white disabled:opacity-50"
          >
            {calling === '108' ? 'Calling...' : '📞 108'}
          </button>
          <button
            onClick={() => handleCall('112')}
            disabled={calling !== null}
            className="emergency-button bg-primary text-white disabled:opacity-50"
          >
            {calling === '112' ? 'Calling...' : '📞 112'}
          </button>
        </div>
        <p className="text-xs text-textMuted text-center mt-2">
          One-tap call shares your location with emergency services (simulated)
        </p>
      </div>

      {/* Action Buttons */}
      <div className="grid grid-cols-2 gap-3">
        <button
          onClick={onFirstAidClick}
          className="btn-outline"
        >
          📋 {texts.firstAidSteps}
        </button>
        <button
          onClick={onEmergencyCardClick}
          className="btn-ghost"
        >
          🆔 Emergency Card
        </button>
      </div>

      {/* Good Samaritan Note */}
      <div className="card p-4 bg-green-50 border-green-200">
        <p className="text-sm text-green-900 font-medium mb-1">{texts.goodSamaritan}</p>
        <p className="text-xs text-green-800">{data.good_samaritan_note}</p>
      </div>

      {/* Cashless Scheme Note */}
      <div className="card p-4 bg-amber-50 border-amber-200">
        <p className="text-sm text-amber-900 font-medium mb-1">⚠️ {texts.cashlessScheme}</p>
        <p className="text-xs text-amber-800">{data.cashless_scheme_note}</p>
      </div>

      {/* Data source disclaimer */}
      <p className="text-xs text-textMuted text-center">
        Data: MoHFW, PM-JAY, NHAI, OSM (some simulated) | Routing: OSRM
      </p>
    </div>
  );
}