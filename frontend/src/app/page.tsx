"use client";

import { useState, useCallback } from "react";
import { useTranslation } from "@/hooks/useTranslation";
import CitySearch from "@/components/CitySearch";
import MapView from "@/components/MapView";
import ResultsPanel from "@/components/ResultsPanel";

export interface AnalysisResult {
  job_id: string;
  status: "pending" | "processing" | "completed" | "failed";
  congestion_segments: any[];
  bottlenecks: any[];
  solutions: any[];
  error?: string;
}

export default function Home() {
  const { t, locale, toggleLocale, dir } = useTranslation();
  const [city, setCity] = useState<{ lat: number; lng: number; name: string } | null>(null);
  const [polygon, setPolygon] = useState<any>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleCitySelect = useCallback((lat: number, lng: number, name: string) => {
    setCity({ lat, lng, name });
    setPolygon(null);
    setResult(null);
    setError(null);
  }, []);

  const handlePolygonCreated = useCallback((geojson: any) => {
    setPolygon(geojson);
    setResult(null);
    setError(null);
  }, []);

  const handleAnalyze = useCallback(async () => {
    if (!polygon || !city) return;

    setAnalyzing(true);
    setError(null);
    setResult(null);

    try {
      const response = await fetch("http://localhost:8000/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          polygon: polygon,
          city: city.name,
        }),
      });

      if (!response.ok) {
        const data = await response.json();
        throw new Error(data.detail || "Analysis failed");
      }

      const { job_id } = await response.json();

      // Poll for results
      const pollInterval = setInterval(async () => {
        const statusRes = await fetch(`http://localhost:8000/api/analyze/${job_id}`);
        const data: AnalysisResult = await statusRes.json();

        if (data.status === "completed" || data.status === "failed") {
          clearInterval(pollInterval);
          setAnalyzing(false);
          setResult(data);
          if (data.error) {
            setError(data.error);
          }
        }
      }, 2000);
    } catch (err: any) {
      setAnalyzing(false);
      setError(err.message || "An error occurred");
    }
  }, [polygon, city]);

  return (
    <div className="min-h-screen flex flex-col" dir={dir}>
      {/* Header */}
      <header className="bg-blue-900 text-white p-4 shadow-lg">
        <div className="container mx-auto flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold">{t("app.title")}</h1>
            <p className="text-sm text-blue-200">{t("app.subtitle")}</p>
          </div>
          <button
            onClick={toggleLocale}
            className="bg-blue-700 hover:bg-blue-600 px-4 py-2 rounded-lg text-sm transition-colors"
          >
            {t("language.switch")}
          </button>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 container mx-auto p-4 flex flex-col lg:flex-row gap-4">
        {/* Left Column: Search + Map */}
        <div className="flex-1 flex flex-col gap-4">
          <CitySearch onCitySelect={handleCitySelect} />

          <div className="flex-1 bg-gray-100 rounded-lg overflow-hidden" style={{ minHeight: "500px" }}>
            <MapView
              city={city}
              onPolygonCreated={handlePolygonCreated}
              congestionSegments={result?.congestion_segments || []}
              solutions={result?.solutions || []}
            />
          </div>

          {/* Analyze Button */}
          {polygon && city && (
            <button
              onClick={handleAnalyze}
              disabled={analyzing}
              className="bg-green-600 hover:bg-green-700 disabled:bg-gray-400 text-white font-bold py-3 px-6 rounded-lg text-lg transition-colors"
            >
              {analyzing ? t("map.analyzing") : t("map.analyze_button")}
            </button>
          )}

          {error && (
            <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded-lg">
              {error}
            </div>
          )}
        </div>

        {/* Right Column: Results */}
        <div className="w-full lg:w-96">
          <ResultsPanel result={result} analyzing={analyzing} />
        </div>
      </main>
    </div>
  );
}