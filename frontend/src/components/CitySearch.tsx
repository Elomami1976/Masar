"use client";

import { useState, useCallback } from "react";
import { useTranslation } from "@/hooks/useTranslation";

interface CitySearchProps {
  onCitySelect: (lat: number, lng: number, name: string) => void;
}

export default function CitySearch({ onCitySelect }: CitySearchProps) {
  const { t } = useTranslation();
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSearch = useCallback(async () => {
    if (!query.trim()) return;

    setLoading(true);
    setError(null);

    try {
      const response = await fetch(
        `http://localhost:8000/api/geocode?q=${encodeURIComponent(query.trim())}`
      );

      if (!response.ok) {
        throw new Error("City not found");
      }

      const data = await response.json();
      onCitySelect(data.lat, data.lng, data.display_name);
    } catch (err: any) {
      setError(err.message || "Search failed");
    } finally {
      setLoading(false);
    }
  }, [query, onCitySelect]);

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if (e.key === "Enter") {
        handleSearch();
      }
    },
    [handleSearch]
  );

  return (
    <div className="flex gap-2">
      <input
        type="text"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder={t("search.placeholder")}
        className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
        dir="auto"
      />
      <button
        onClick={handleSearch}
        disabled={loading || !query.trim()}
        className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white px-6 py-2 rounded-lg transition-colors"
      >
        {loading ? "..." : t("search.button")}
      </button>
      {error && (
        <p className="text-red-500 text-sm mt-1">{error}</p>
      )}
    </div>
  );
}