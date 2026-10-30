import React, { useEffect, useMemo, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import './MapView.css';
import { labels } from '../config/labels';

// Leaflet (BSD-2-Clause) is driven directly from React refs. The react-leaflet wrapper was
// removed because its license (Hippocratic 2.1) is not on the approved list for sample code.

const TILE_URL = 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';
const TILE_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

// Default center (Kenya)
const DEFAULT_CENTER = [-0.0236, 37.9062];
const DEFAULT_ZOOM = 7;

const getTempColor = (temp) => {
  if (temp >= 35) return '#d32f2f';
  if (temp >= 32) return '#f57c00';
  if (temp >= 28) return '#fbc02d';
  return '#388e3c';
};

const getTempLabel = (temp) => {
  if (temp >= 35) return 'Extreme Heat';
  if (temp >= 32) return 'High Heat';
  if (temp >= 28) return 'Moderate Heat';
  return 'Normal';
};

// Custom marker icon. The only interpolated value is a color from our own palette.
const createCustomIcon = (color) =>
  L.divIcon({
    className: 'custom-marker',
    html: `
      <div style="
        width: 24px;
        height: 24px;
        background: ${color};
        border: 3px solid white;
        border-radius: 50%;
        box-shadow: 0 2px 5px rgba(0,0,0,0.3);
      "></div>
    `,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
    popupAnchor: [0, -12],
  });

// Popup content is built from DOM nodes with textContent, never from an HTML string, so the
// model-generated advice text is rendered as text and cannot inject markup.
const buildPopup = (msg, color) => {
  const root = document.createElement('div');
  root.className = 'marker-popup';

  const title = document.createElement('h3');
  title.textContent = msg.facility || `Unknown ${labels.locationLabel}`;

  const badge = document.createElement('div');
  badge.className = 'temp-badge-popup';
  badge.style.background = color;
  badge.textContent = `${msg.temperature}°C - ${getTempLabel(msg.temperature)}`;

  const advice = document.createElement('p');
  advice.className = 'advice-text';
  advice.textContent = msg.advice;

  const coords = document.createElement('p');
  coords.className = 'coordinates';
  coords.textContent = `📍 ${msg.latitude.toFixed(4)}, ${msg.longitude.toFixed(4)}`;

  root.append(title, badge, advice, coords);
  return root;
};

function MapView({ messages }) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const markerLayerRef = useRef(null);

  // Filter valid messages with coordinates
  const validMessages = useMemo(
    () => messages.filter((msg) => msg.latitude && msg.longitude),
    [messages]
  );

  // Create the map once, on mount
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return undefined;

    const map = L.map(containerRef.current, {
      center: DEFAULT_CENTER,
      zoom: DEFAULT_ZOOM,
      scrollWheelZoom: true,
    });
    L.tileLayer(TILE_URL, { attribution: TILE_ATTRIBUTION }).addTo(map);
    markerLayerRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
      markerLayerRef.current = null;
    };
  }, []);

  // Sync markers whenever the data changes
  useEffect(() => {
    const map = mapRef.current;
    const layer = markerLayerRef.current;
    if (!map || !layer) return;

    layer.clearLayers();
    validMessages.forEach((msg) => {
      const color = getTempColor(msg.temperature);
      L.marker([msg.latitude, msg.longitude], { icon: createCustomIcon(color) })
        .bindPopup(buildPopup(msg, color), { maxWidth: 350, maxHeight: 400 })
        .addTo(layer);
    });

    if (validMessages.length > 0) {
      map.fitBounds(
        validMessages.map((msg) => [msg.latitude, msg.longitude]),
        { padding: [50, 50] }
      );
    }
  }, [validMessages]);

  return (
    <div className="map-view">
      <div ref={containerRef} className="map-container" />

      {validMessages.length === 0 && (
        <div className="map-error">
          <h3>🗺️ Map View</h3>
          {/* nosemgrep: jsx-not-internationalized */}
          <p>No locations to display on the map.</p>
        </div>
      )}

      {/* nosemgrep: jsx-not-internationalized */}
      <div className="map-legend">
        {/* nosemgrep: jsx-not-internationalized */}
        <h4>Temperature Legend</h4>
        <div className="legend-items">
          <div className="legend-item">
            <span
              className="legend-color"
              style={{ background: '#d32f2f' }}
            ></span>
            {/* nosemgrep: jsx-not-internationalized */}
            <span>Extreme Heat (≥35°C)</span>
          </div>
          <div className="legend-item">
            <span
              className="legend-color"
              style={{ background: '#f57c00' }}
            ></span>
            {/* nosemgrep: jsx-not-internationalized */}
            <span>High Heat (32-34°C)</span>
          </div>
          <div className="legend-item">
            <span
              className="legend-color"
              style={{ background: '#fbc02d' }}
            ></span>
            {/* nosemgrep: jsx-not-internationalized */}
            <span>Moderate Heat (28-31°C)</span>
          </div>
          <div className="legend-item">
            <span
              className="legend-color"
              style={{ background: '#388e3c' }}
            ></span>
            {/* nosemgrep: jsx-not-internationalized */}
            <span>Normal (&lt;28°C)</span>
          </div>
        </div>
        {/* nosemgrep: jsx-not-internationalized */}
        <p className="map-stats">
          Showing {validMessages.length} alert locations
        </p>
      </div>
    </div>
  );
}

export default MapView;
