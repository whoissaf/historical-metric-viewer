# ADR 0003: Cross-Segment Divergence Definition

## Status
Accepted

## Context
Cross-segment pattern detection identifies themes appearing in ≥2 segments. We need an operational, auditable definition of "divergence" — not a vague LLM prompt instruction.

## Decision
Divergence has two components stored in `CrossSegmentPattern`:

1. **Quantitative ratio**: For each theme+period, compute pairwise segment count ratios:
   - `bottom_vs_middle = bottom_count / max(middle_count, 1)`
   - `bottom_vs_elite = bottom_count / max(elite_count, 1)`
   - `middle_vs_elite = middle_count / max(elite_count, 1)`
   Store as `segment_ratios` JSON.

2. **Qualitative text**: LLM-generated `divergence` field describing where segments disagree or experience differently (e.g., "Bottom segment reports predatory lending as immediate survival threat; Middle segment frames it as regulatory barrier to fintech innovation; Elite segment mentions only in macro policy context").

Threshold for "significant divergence": any pairwise ratio > 5.0 or < 0.2 (i.e., one segment has 5x+ or 5x- the complaint volume of another for same theme).

No magic numbers in code — thresholds configurable via `settings.divergence_ratio_threshold` (default 5.0).

## Consequences
- Quantitative ratios enable automated alerting and dashboard sorting
- Qualitative text preserves nuance for human review
- Configurable threshold avoids hardcoded magic numbers
- `segments_present` array enables fast filtering: `WHERE 'bottom' = ANY(segments_present)`