"use client";

import { useTranslation } from "@/hooks/useTranslation";
import type { AnalysisResult } from "@/app/page";

interface ResultsPanelProps {
  result: AnalysisResult | null;
  analyzing: boolean;
}

const SOLUTION_LABELS: Record<string, { ar: string; en: string }> = {
  road_widening: { ar: "توسعة الطريق", en: "Road Widening" },
  overpass_bridge: { ar: "جسر علوي", en: "Overpass / Bridge" },
  tunnel: { ar: "نفق", en: "Tunnel" },
  smart_signals: { ar: "إشارات ذكية", en: "Smart Signals" },
  one_way_conversion: { ar: "اتجاه واحد", en: "One-Way Conversion" },
  roundabout_redesign: { ar: "إعادة تصميم دوار", en: "Roundabout Redesign" },
  new_parallel_route: { ar: "طريق موازٍ", en: "New Parallel Route" },
  bus_lane: { ar: "مسار حافلات", en: "Bus Lane" },
};

function formatCost(cost: number): string {
  if (cost >= 1_000_000) {
    return `$${(cost / 1_000_000).toFixed(1)}M`;
  }
  if (cost >= 1_000) {
    return `$${(cost / 1_000).toFixed(0)}K`;
  }
  return `$${cost.toFixed(0)}`;
}

export default function ResultsPanel({ result, analyzing }: ResultsPanelProps) {
  const { t, locale } = useTranslation();

  if (analyzing) {
    return (
      <div className="bg-white rounded-lg shadow-lg p-6">
        <h2 className="text-xl font-bold mb-4">{t("results.title")}</h2>
        <div className="flex items-center justify-center py-8">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-900"></div>
          <span className="mr-2 text-gray-600">{t("status.processing")}</span>
        </div>
      </div>
    );
  }

  if (!result || result.status !== "completed") {
    return (
      <div className="bg-white rounded-lg shadow-lg p-6">
        <h2 className="text-xl font-bold mb-4">{t("results.title")}</h2>
        <p className="text-gray-500 text-center py-8">
          {t("results.no_results")}
        </p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow-lg p-6 space-y-6">
      <h2 className="text-xl font-bold">{t("results.title")}</h2>

      {/* Summary */}
      <div className="bg-blue-50 rounded-lg p-4">
        <p className="text-sm text-blue-800">
          <span className="font-bold">{result.congestion_segments.length}</span> road segments analyzed
        </p>
        <p className="text-sm text-blue-800">
          <span className="font-bold">{result.bottlenecks.length}</span> bottlenecks detected
        </p>
      </div>

      {/* Solutions */}
      {result.solutions.length > 0 && (
        <div>
          <h3 className="font-bold text-lg mb-3">{t("results.solutions")}</h3>
          <div className="space-y-4">
            {result.solutions.map((sol, idx) => {
              const label = SOLUTION_LABELS[sol.type] || { ar: sol.type, en: sol.type };
              const name = locale === "ar" ? label.ar : label.en;
              const colors = ["border-blue-500", "border-purple-500", "border-cyan-500"];

              return (
                <div
                  key={idx}
                  className={`border-r-4 ${colors[idx]} bg-gray-50 rounded-lg p-4`}
                >
                  <div className="flex items-center justify-between mb-2">
                    <h4 className="font-bold text-sm">
                      #{idx + 1} {name}
                    </h4>
                    <span className="text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded-full">
                      Score: {sol.score.toFixed(2)}
                    </span>
                  </div>

                  <p className="text-sm text-gray-600 mb-2">
                    {locale === "ar" ? sol.description_ar : sol.description_en}
                  </p>

                  <div className="grid grid-cols-2 gap-2 text-sm">
                    <div>
                      <span className="text-gray-500">{t("results.cost_range")}:</span>
                      <br />
                      <span className="font-semibold">
                        {formatCost(sol.cost_range_low)} – {formatCost(sol.cost_range_high)}
                      </span>
                    </div>
                    <div>
                      <span className="text-gray-500">{t("results.improvement")}:</span>
                      <br />
                      <span className="font-semibold text-green-600">
                        {sol.improvement_pct}%
                      </span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Bottlenecks */}
      {result.bottlenecks.length > 0 && (
        <div>
          <h3 className="font-bold text-lg mb-3">{t("results.bottlenecks")}</h3>
          <div className="space-y-2">
            {result.bottlenecks.slice(0, 5).map((bn, idx) => (
              <div key={idx} className="bg-red-50 rounded-lg p-3 text-sm">
                <div className="flex justify-between">
                  <span className="font-medium">
                    {bn.road_name || `Bottleneck #${idx + 1}`}
                  </span>
                  <span className="text-red-600 font-bold">
                    {Math.round(bn.congestion_index * 100)}%
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}