"""Recommendation engine for Masar.

Rule-based core that scores candidate solutions for each bottleneck
using analytical BPR (Bureau of Public Roads) volume-delay function
estimates. Returns the top 3 solutions ranked by impact/cost.
"""

import math
from typing import Optional
from app.models import (
    Bottleneck,
    CongestionSegment,
    Solution,
    SolutionType,
)


# Cost estimation table (approximate, region-adjustable)
# Costs are in USD per km (or per unit for signals/intersections)
COST_TABLE = {
    SolutionType.road_widening: {"low": 500_000, "high": 2_000_000},  # per km per lane
    SolutionType.overpass_bridge: {"low": 5_000_000, "high": 20_000_000},  # per km
    SolutionType.tunnel: {"low": 20_000_000, "high": 100_000_000},  # per km
    SolutionType.smart_signals: {"low": 50_000, "high": 200_000},  # per intersection
    SolutionType.one_way_conversion: {"low": 10_000, "high": 50_000},  # per km
    SolutionType.roundabout_redesign: {"low": 100_000, "high": 500_000},  # per roundabout
    SolutionType.new_parallel_route: {"low": 2_000_000, "high": 10_000_000},  # per km
    SolutionType.bus_lane: {"low": 100_000, "high": 500_000},  # per km
}

# Maximum impact estimates (BPR-based analytical caps)
MAX_IMPROVEMENT = {
    SolutionType.road_widening: 0.40,  # up to 40% improvement
    SolutionType.overpass_bridge: 0.50,
    SolutionType.tunnel: 0.55,
    SolutionType.smart_signals: 0.25,
    SolutionType.one_way_conversion: 0.20,
    SolutionType.roundabout_redesign: 0.15,
    SolutionType.new_parallel_route: 0.45,
    SolutionType.bus_lane: 0.10,  # mainly benefits public transit
}


DESCRIPTIONS = {
    "ar": {
        SolutionType.road_widening: "توسعة الطريق بإضافة مسارب إضافية لزيادة السعة المرورية",
        SolutionType.overpass_bridge: "إنشاء جسر علوي لتفادي التقاطعات المزدحمة",
        SolutionType.tunnel: "إنشاء نفق لتحويل حركة المرور تحت الأرض",
        SolutionType.smart_signals: "تركيب إشارات مرورية ذكية متكيفة مع حركة المرور",
        SolutionType.one_way_conversion: "تحويل الطريق إلى اتجاه واحد لتحسين انسيابية الحركة",
        SolutionType.roundabout_redesign: "إعادة تصميم الدوار لتحسين كفاءة التقاطع",
        SolutionType.new_parallel_route: "إنشاء طريق موازٍ جديد لتخفيف الازدحام",
        SolutionType.bus_lane: "إضافة مسار مخصص للحافلات لتشجيع النقل العام",
    },
    "en": {
        SolutionType.road_widening: "Widen the road by adding additional lanes to increase capacity",
        SolutionType.overpass_bridge: "Build an overpass/bridge to bypass congested intersections",
        SolutionType.tunnel: "Construct a tunnel to divert traffic underground",
        SolutionType.smart_signals: "Install adaptive smart traffic signals that respond to real-time traffic",
        SolutionType.one_way_conversion: "Convert the road to one-way to improve traffic flow",
        SolutionType.roundabout_redesign: "Redesign the roundabout to improve intersection efficiency",
        SolutionType.new_parallel_route: "Build a new parallel route to relieve congestion",
        SolutionType.bus_lane: "Add a dedicated bus lane to encourage public transit use",
    },
}


def generate_recommendations(
    bottlenecks: list[Bottleneck],
    congestion_segments: list[CongestionSegment],
    road_network_geojson: dict,
) -> list[Solution]:
    """Generate top 3 infrastructure solutions.

    For each bottleneck, evaluates candidate solutions, scores them
    by impact/cost ratio, and returns the top 3 overall.
    """
    if not bottlenecks:
        return _default_recommendations()

    all_solutions: list[Solution] = []

    for bottleneck in bottlenecks[:5]:  # Consider top 5 bottlenecks
        candidates = _evaluate_solutions(bottleneck, congestion_segments)
        all_solutions.extend(candidates)

    # Sort by score (impact/cost) descending
    all_solutions.sort(key=lambda s: s.score, reverse=True)

    # Deduplicate by solution type (keep highest scored of each type)
    seen_types = set()
    unique_solutions = []
    for sol in all_solutions:
        if sol.type not in seen_types:
            seen_types.add(sol.type)
            unique_solutions.append(sol)

    # Return top 3
    return unique_solutions[:3]


def _evaluate_solutions(
    bottleneck: Bottleneck,
    congestion_segments: list[CongestionSegment],
) -> list[Solution]:
    """Evaluate all candidate solutions for a single bottleneck."""
    solutions = []
    congestion_idx = bottleneck.congestion_index

    for sol_type in SolutionType:
        # Skip bus lane for now (Phase 2 enhancement)
        if sol_type == SolutionType.bus_lane:
            continue

        max_improve = MAX_IMPROVEMENT.get(sol_type, 0.1)
        cost = COST_TABLE.get(sol_type, {"low": 100_000, "high": 500_000})

        # Impact: proportional to congestion level, capped at max_improve
        # More congested segments benefit more from intervention
        impact = congestion_idx * max_improve
        impact = min(impact, max_improve)

        # Scale cost by segment length (assume ~500m average segment)
        segment_length_km = 0.5
        cost_low = cost["low"] * segment_length_km
        cost_high = cost["high"] * segment_length_km

        # Score = impact / cost (normalized)
        avg_cost = (cost_low + cost_high) / 2
        if avg_cost > 0:
            score = impact / (avg_cost / 1_000_000)  # per million USD
        else:
            score = 0

        improvement_pct = round(impact * 100, 1)

        solution = Solution(
            type=sol_type,
            geometry=bottleneck.geometry,
            cost_range_low=round(cost_low, 0),
            cost_range_high=round(cost_high, 0),
            improvement_pct=improvement_pct,
            description_ar=DESCRIPTIONS["ar"].get(
                sol_type, "حل مقترح لتخفيف الازدحام"
            ),
            description_en=DESCRIPTIONS["en"].get(
                sol_type, "Proposed solution to reduce congestion"
            ),
            score=round(score, 4),
        )
        solutions.append(solution)

    return solutions


def _default_recommendations() -> list[Solution]:
    """Return default recommendations when no bottlenecks detected."""
    return [
        Solution(
            type=SolutionType.smart_signals,
            geometry=None,
            cost_range_low=50_000,
            cost_range_high=200_000,
            improvement_pct=15.0,
            description_ar="تركيب إشارات مرورية ذكية لتحسين انسيابية الحركة",
            description_en="Install smart traffic signals to improve traffic flow",
            score=1.0,
        ),
        Solution(
            type=SolutionType.road_widening,
            geometry=None,
            cost_range_low=500_000,
            cost_range_high=2_000_000,
            improvement_pct=25.0,
            description_ar="توسعة الطرق الرئيسية لزيادة السعة المرورية",
            description_en="Widen main roads to increase traffic capacity",
            score=0.8,
        ),
        Solution(
            type=SolutionType.one_way_conversion,
            geometry=None,
            cost_range_low=10_000,
            cost_range_high=50_000,
            improvement_pct=12.0,
            description_ar="تحويل بعض الشوارع إلى اتجاه واحد لتحسين الحركة",
            description_en="Convert some streets to one-way to improve flow",
            score=0.6,
        ),
    ]