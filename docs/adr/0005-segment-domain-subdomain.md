# ADR 0005: Segment, Domain, and Subdomain Taxonomy

## Status
Accepted

## Context
The GCIS system ingests pain points from multiple sources (CFPB complaints, Hacker News, Google Play reviews, elite RSS feeds). Each pain point needs to be categorized for cross-segment analysis. The original design conflated "segment" (economic class) with "domain" (industry sector), using labels like "financial_services", "developer_tools", "consumer_apps" as segments.

## Decision
We establish a three-level taxonomy:

1. **Segment** (economic class) — closed enum: `{bottom, middle, elite}`
   - `bottom`: consumer-facing, mass-market (CFPB complaints, consumer apps, general public pain points)
   - `middle`: professional, productivity, B2B tools (Hacker News, productivity apps, fintech apps)
   - `elite`: curated expert/insider sources (Stratechery, Ben Evans, TechCrunch, The Verge, HN RSS)

2. **Domain** (sector) — closed enum: `{finance, technology, health, public_services, food_security, disaster, education, labor, housing, other}`
   - Assigned per connector based on source nature
   - CFPB → `finance`
   - HN Algolia → `technology`
   - Google Play → varies by app category (mostly `technology`, some `finance`, `labor`, `health`, etc.)
   - Elite RSS → `technology` (all are tech press); business news feeds may use `finance` or `labor`

3. **Subdomain** (industry vertical) — free-form string, nullable, indexed
   - Fine-grained classification within a domain
   - Stored as `PainPoint.subdomain` column (indexed) AND mirrored in `PainPoint.metadata.subdomain` for connector convenience
   - Examples: `banking`, `credit_reporting`, `lending` (finance); `frontend`, `backend`, `devops`, `ai_ml` (technology); `music_streaming`, `messaging`, `ride_sharing` (technology/labor)
   - Connectors populate this based on source-specific taxonomy (CFPB product field, HN keywords, Play Store app category, RSS feed config)

## Consequences
- **Positive**: Clear separation of economic class (segment) from sector (domain) enables meaningful cross-segment analysis (e.g., "pricing pain points in bottom vs elite segments within technology domain")
- **Positive**: Subdomain provides drill-down capability without exploding the domain enum
- **Positive**: Indexed subdomain column supports efficient filtering/aggregation
- **Negative**: Requires migration to add `subdomain` column to `pain_points` table
- **Negative**: Connectors must be updated to populate all three fields correctly

## Implementation Notes
- Segment values: `bottom`, `middle`, `elite` (lowercase, no underscores)
- Domain values: use closed enum exactly as specified
- Subdomain: free-form but recommend lowercase with underscores; indexed for query performance
- All connectors (02, 04, 05, 06) updated to emit correct segment/domain/subdomain
- Intelligence layer (07) and PRD generator (08) use segment values `bottom`/`middle`/`elite` in examples
- LLM status enum remains `{pending, processing, completed, failed}` (no `classified`/`themed`)