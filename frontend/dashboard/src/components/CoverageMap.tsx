'use client';

import { useEffect, useRef } from 'react';
import maplibregl from 'maplibre-gl';

interface CoverageMapProps {
  map: maplibregl.Map | null;
  coverageData: any;
  traumaDeserts: any[];
  hospitals: any[];
  firstAidNodes: any[];
  ambulanceBases: any[];
}

export function CoverageMap({
  map,
  coverageData,
  traumaDeserts,
  hospitals,
  firstAidNodes,
  ambulanceBases
}: CoverageMapProps) {
  const layersAdded = useRef(false);

  useEffect(() => {
    if (!map) return;

    const cellFeatures = traumaDeserts.flatMap((stretch: any) =>
      stretch.cells?.map((cell: any) => ({
        type: 'Feature',
        properties: {
          km_start: cell.km_start,
          km_end: cell.km_end,
          drive_time_30min: cell.drive_time_30min,
          drive_time_60min: cell.drive_time_60min,
          priority_score: cell.priority_score,
          mobile_coverage_quality: cell.mobile_coverage_quality
        },
        geometry: cell.geometry
      })) || []
    );

    const hospitalFeatures = hospitals.map((h: any) => ({
      type: 'Feature',
      properties: {
        name: h.name,
        address: h.address,
        phone: h.phone,
        trauma_level: h.trauma_level,
        trauma_capable: h.trauma_capable,
        has_blood_bank: h.blood_bank,
        has_ct_scan: h.ct_scan,
        is_simulated: h.is_simulated
      },
      geometry: h.geometry
    }));

    const nodeFeatures = firstAidNodes.map((n: any) => ({
      type: 'Feature',
      properties: {
        name: n.name,
        node_type: n.node_type,
        address: n.address,
        phone: n.phone,
        has_first_aid_kit: n.has_first_aid_kit,
        has_trained_staff: n.has_trained_staff,
        is_simulated: n.is_simulated
      },
      geometry: n.geometry
    }));

    const baseFeatures = ambulanceBases.map((b: any) => ({
      type: 'Feature',
      properties: {
        name: b.name,
        base_type: b.base_type,
        address: b.address,
        phone: b.phone,
        ambulances_count: b.ambulances_count,
        is_simulated: b.is_simulated
      },
      geometry: b.geometry
    }));

    if (layersAdded.current) {
      (map.getSource('grid-cells') as maplibregl.GeoJSONSource | undefined)?.setData({
        type: 'FeatureCollection',
        features: cellFeatures as any
      });
      (map.getSource('hospitals') as maplibregl.GeoJSONSource | undefined)?.setData({
        type: 'FeatureCollection',
        features: hospitalFeatures as any
      });
      (map.getSource('first-aid-nodes') as maplibregl.GeoJSONSource | undefined)?.setData({
        type: 'FeatureCollection',
        features: nodeFeatures as any
      });
      (map.getSource('ambulance-bases') as maplibregl.GeoJSONSource | undefined)?.setData({
        type: 'FeatureCollection',
        features: baseFeatures as any
      });
      return;
    }

    // Add corridor line
    if (!map.getSource('corridor')) {
      map.addSource('corridor', {
        type: 'geojson',
        data: {
          type: 'Feature',
          properties: {},
          geometry: {
            type: 'LineString',
            coordinates: [
              [80.2707, 13.0827],
              [80.2280, 13.0067],
              [79.9865, 12.7907],
              [79.8307, 12.5250],
              [79.1325, 11.9347],
              [78.7047, 11.0168],
              [78.6969, 10.7905]
            ]
          }
        }
      });

      map.addLayer({
        id: 'corridor-line',
        type: 'line',
        source: 'corridor',
        paint: {
          'line-color': '#000000',
          'line-width': 3,
          'line-opacity': 0.8
        }
      });
    }

    // Add grid cells with coverage colors
    if (!map.getSource('grid-cells')) {
      const cellFeatures = traumaDeserts.flatMap((stretch: any) =>
        stretch.cells?.map((cell: any) => ({
          type: 'Feature',
          properties: {
            km_start: cell.km_start,
            km_end: cell.km_end,
            drive_time_30min: cell.drive_time_30min,
            drive_time_60min: cell.drive_time_60min,
            priority_score: cell.priority_score,
            mobile_coverage_quality: cell.mobile_coverage_quality
          },
          geometry: cell.geometry
        })) || []
      );

      map.addSource('grid-cells', {
        type: 'geojson',
        data: {
          type: 'FeatureCollection',
          features: cellFeatures
        }
      });

      map.addLayer({
        id: 'grid-cells-fill',
        type: 'fill',
        source: 'grid-cells',
        paint: {
          'fill-color': [
            'case',
            ['==', ['get', 'drive_time_30min'], true],
            '#008000',
            ['==', ['get', 'drive_time_60min'], true],
            '#FF8C00',
            '#CC0000'
          ],
          'fill-opacity': 0.4,
          'fill-outline-color': '#FFFFFF'
        }
      });

      map.addLayer({
        id: 'grid-cells-outline',
        type: 'line',
        source: 'grid-cells',
        paint: {
          'line-color': '#FFFFFF',
          'line-width': 1,
          'line-opacity': 0.6
        }
      });
    }

    // Add hospitals
    if (!map.getSource('hospitals')) {
      map.addSource('hospitals', {
        type: 'geojson',
        data: {
          type: 'FeatureCollection',
          features: hospitals.map((h: any) => ({
            type: 'Feature',
            properties: {
              name: h.name,
              address: h.address,
              phone: h.phone,
              trauma_level: h.trauma_level,
              trauma_capable: h.trauma_capable,
              has_blood_bank: h.blood_bank,
              has_ct_scan: h.ct_scan,
              is_simulated: h.is_simulated
            },
            geometry: h.geometry
          }))
        }
      });

      map.addLayer({
        id: 'hospitals-circle',
        type: 'circle',
        source: 'hospitals',
        paint: {
          'circle-radius': 8,
          'circle-color': '#DC2626',
          'circle-stroke-width': 2,
          'circle-stroke-color': '#FFFFFF'
        }
      });
    }

    // Add first aid nodes
    if (!map.getSource('first-aid-nodes')) {
      map.addSource('first-aid-nodes', {
        type: 'geojson',
        data: {
          type: 'FeatureCollection',
          features: firstAidNodes.map((n: any) => ({
            type: 'Feature',
            properties: {
              name: n.name,
              node_type: n.node_type,
              address: n.address,
              phone: n.phone,
              has_first_aid_kit: n.has_first_aid_kit,
              has_trained_staff: n.has_trained_staff,
              is_simulated: n.is_simulated
            },
            geometry: n.geometry
          }))
        }
      });

      map.addLayer({
        id: 'first-aid-nodes-circle',
        type: 'circle',
        source: 'first-aid-nodes',
        paint: {
          'circle-radius': 6,
          'circle-color': '#F59E0B',
          'circle-stroke-width': 2,
          'circle-stroke-color': '#FFFFFF'
        }
      });
    }

    // Add ambulance bases
    if (!map.getSource('ambulance-bases')) {
      map.addSource('ambulance-bases', {
        type: 'geojson',
        data: {
          type: 'FeatureCollection',
          features: ambulanceBases.map((b: any) => ({
            type: 'Feature',
            properties: {
              name: b.name,
              base_type: b.base_type,
              address: b.address,
              phone: b.phone,
              ambulances_count: b.ambulances_count,
              is_simulated: b.is_simulated
            },
            geometry: b.geometry
          }))
        }
      });

      map.addLayer({
        id: 'ambulance-bases-circle',
        type: 'circle',
        source: 'ambulance-bases',
        paint: {
          'circle-radius': 7,
          'circle-color': '#2563EB',
          'circle-stroke-width': 2,
          'circle-stroke-color': '#FFFFFF'
        }
      });
    }

    layersAdded.current = true;

    // Add click handlers for popups
    const handleClick = (e: any) => {
      const features = map.queryRenderedFeatures(e.point);
      if (features.length === 0) return;

      const feature = features[0];
      const props = feature.properties;

      let content = '';
      if (props.trauma_level) {
        content = `
          <strong>${props.name}</strong><br/>
          ${props.address || ''}<br/>
          ${props.phone ? `📞 ${props.phone}` : ''}<br/>
          Trauma: ${props.trauma_level}<br/>
          Blood Bank: ${props.has_blood_bank ? 'Yes' : 'No'}<br/>
          CT Scan: ${props.has_ct_scan ? 'Yes' : 'No'}<br/>
          ${props.is_simulated ? '<em>(Simulated)</em>' : ''}
        `;
      } else if (props.node_type) {
        content = `
          <strong>${props.name}</strong><br/>
          Type: ${props.node_type}<br/>
          ${props.address || ''}<br/>
          ${props.phone ? `📞 ${props.phone}` : ''}<br/>
          First Aid Kit: ${props.has_first_aid_kit ? 'Yes' : 'No'}<br/>
          Trained Staff: ${props.has_trained_staff ? 'Yes' : 'No'}<br/>
          ${props.is_simulated ? '<em>(Simulated)</em>' : ''}
        `;
      } else if (props.base_type) {
        content = `
          <strong>${props.name}</strong><br/>
          Type: ${props.base_type}<br/>
          ${props.address || ''}<br/>
          ${props.phone ? `📞 ${props.phone}` : ''}<br/>
          Ambulances: ${props.ambulances_count}<br/>
          ${props.is_simulated ? '<em>(Simulated)</em>' : ''}
        `;
      }

      if (content) {
        new maplibregl.Popup()
          .setLngLat(e.lngLat)
          .setHTML(content)
          .addTo(map);
      }
    };

    map.on('click', handleClick);

    return () => {
      map.off('click', handleClick);
    };
  }, [map, traumaDeserts, hospitals, firstAidNodes, ambulanceBases]);

  return null;
}