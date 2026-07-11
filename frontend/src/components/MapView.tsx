"use client";

import { useEffect, useRef, useCallback } from "react";
import { useTranslation } from "@/hooks/useTranslation";

interface MapViewProps {
  city: { lat: number; lng: number; name: string } | null;
  onPolygonCreated: (geojson: any) => void;
  congestionSegments: any[];
  solutions: any[];
}

export default function MapView({
  city,
  onPolygonCreated,
  congestionSegments,
  solutions,
}: MapViewProps) {
  const { t } = useTranslation();
  const mapRef = useRef<any>(null);
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const drawnItemsRef = useRef<any>(null);
  const leafletRef = useRef<any>(null);

  // Initialize map
  useEffect(() => {
    if (typeof window === "undefined") return;
    if (mapRef.current) return;

    const initMap = async () => {
      // Dynamically import Leaflet
      const L = (await import("leaflet")).default;
      await import("leaflet-draw");
      leafletRef.current = L;

      if (!mapContainerRef.current) return;

      // Fix default icon paths
      delete (L.Icon.Default.prototype as any)._getIconUrl;
      L.Icon.Default.mergeOptions({
        iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
        iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
        shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
      });

      const map = L.map(mapContainerRef.current).setView([25.0, 45.0], 5);

      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors",
        maxZoom: 19,
      }).addTo(map);

      // Draw control
      drawnItemsRef.current = new L.FeatureGroup();
      map.addLayer(drawnItemsRef.current);

      const drawControl = new L.Control.Draw({
        draw: {
          polygon: {
            allowIntersection: false,
            showArea: true,
            shapeOptions: { color: "#2563eb", weight: 2 },
          },
          rectangle: {
            shapeOptions: { color: "#2563eb", weight: 2 },
          },
          circle: false,
          circlemarker: false,
          marker: false,
          polyline: false,
        },
        edit: {
          featureGroup: drawnItemsRef.current,
        },
      });
      map.addControl(drawControl);

      map.on(L.Draw.Event.CREATED, (event: any) => {
        drawnItemsRef.current.clearLayers();
        drawnItemsRef.current.addLayer(event.layer);
        const geojson = event.layer.toGeoJSON();
        onPolygonCreated(geojson.geometry);
      });

      mapRef.current = map;
    };

    initMap();

    return () => {
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
      }
    };
  }, [onPolygonCreated]);

  // Fly to city when selected
  useEffect(() => {
    if (!mapRef.current || !city) return;
    mapRef.current.flyTo([city.lat, city.lng], 13, { duration: 2 });
  }, [city]);

  // Draw congestion heat layer
  useEffect(() => {
    if (!mapRef.current || congestionSegments.length === 0) return;

    const L = leafletRef.current;
    if (!L) return;

    // Remove old congestion layer
    const oldLayer = (mapRef.current as any)._congestionLayer;
    if (oldLayer) {
      mapRef.current.removeLayer(oldLayer);
    }

    const features = congestionSegments.map((seg: any) => ({
      type: "Feature",
      geometry: seg.geometry,
      properties: {
        congestionIndex: seg.congestion_index,
        roadName: seg.road_name,
        roadClass: seg.road_class,
      },
    }));

    const geojsonLayer = L.geoJSON(
      { type: "FeatureCollection", features },
      {
        style: (feature: any) => {
          const idx = feature.properties.congestionIndex || 0;
          const color = idx > 0.7 ? "#dc2626" : idx > 0.4 ? "#f59e0b" : "#22c55e";
          return {
            color,
            weight: 3,
            opacity: 0.8,
          };
        },
        onEachFeature: (feature: any, layer: any) => {
          const idx = feature.properties.congestionIndex || 0;
          const pct = Math.round(idx * 100);
          layer.bindPopup(
            `<b>${feature.properties.roadName || "Unnamed road"}</b><br/>` +
              `Congestion: ${pct}%<br/>` +
              `Class: ${feature.properties.roadClass}`
          );
        },
      }
    );

    geojsonLayer.addTo(mapRef.current);
    (mapRef.current as any)._congestionLayer = geojsonLayer;
  }, [congestionSegments]);

  // Draw solutions
  useEffect(() => {
    if (!mapRef.current || solutions.length === 0) return;

    const L = leafletRef.current;
    if (!L) return;

    // Remove old solutions layer
    const oldLayer = (mapRef.current as any)._solutionsLayer;
    if (oldLayer) {
      mapRef.current.removeLayer(oldLayer);
    }

    const colors = ["#2563eb", "#7c3aed", "#0891b2"];
    const features = solutions.map((sol: any, idx: number) => ({
      type: "Feature",
      geometry: sol.geometry,
      properties: {
        type: sol.type,
        improvement: sol.improvement_pct,
        costLow: sol.cost_range_low,
        costHigh: sol.cost_range_high,
        description: sol.description_en,
        color: colors[idx % colors.length],
      },
    }));

    const geojsonLayer = L.geoJSON(
      { type: "FeatureCollection", features },
      {
        style: (feature: any) => ({
          color: feature.properties.color,
          weight: 4,
          opacity: 0.9,
          dashArray: "10, 5",
        }),
        onEachFeature: (feature: any, layer: any) => {
          const p = feature.properties;
          const costStr = `$${(p.costLow / 1000).toFixed(0)}K - $${(p.costHigh / 1000).toFixed(0)}K`;
          layer.bindPopup(
            `<b>${p.type.replace(/_/g, " ")}</b><br/>` +
              `Improvement: ${p.improvement}%<br/>` +
              `Cost: ${costStr}<br/>` +
              `${p.description}`
          );
        },
      }
    );

    geojsonLayer.addTo(mapRef.current);
    (mapRef.current as any)._solutionsLayer = geojsonLayer;
  }, [solutions]);

  return (
    <div
      ref={mapContainerRef}
      className="w-full h-full"
      style={{ minHeight: "500px" }}
    />
  );
}