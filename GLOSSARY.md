# Glossary — Global Complaint Intelligence System (GCIS)

## Core Concepts

**PainPoint**
: A normalized complaint record from any source. Immutable once ingested. Fields: `source`, `source_id`, `segment`, `region`, `domain`, `title`, `body`, `url`, `score`, `num_comments`, `created_utc`, `author`, `dedup_hash`, `ingested_at`, `llm_status`.

**Segment**
: Socio-economic tier of the complaint author. Closed enum: `bottom` (grassroots, low-income, humanitarian), `middle` (professionals, developers, SME owners, consumers), `elite` (institutional, policy, macroeconomic, investor).

**Domain**
: Thematic category of the complaint. Closed enum (canonical English): `finance`, `technology`, `health`, `public_services`, `food_security`, `disaster`, `education`, `labor`, `housing`, `other`. Indonesian aliases accepted at API boundary only (mapped via config constants).

**Theme**
: Specific recurring issue pattern detected by LLM within a domain (e.g., `predatory_lending`, `unauthorized_charges`, `debt_collection_harassment`). Free-text but validated against extracted themes in DB. Distinct from `domain`.

**Region**
: Geographic scope. ISO 3166-1 alpha-2 code (`US`, `ID`, `CN`, `DE`, etc.) or reserved sentinel `GLOBAL` for non-geographic sources (e.g., Hacker News, global RSS).

**Source**
: Origin system of the complaint. Values: `cfpb`, `hn_algolia`, `playstore`, `reddit`, `rss_elite`, `g2`, `twitter`, `appstore`.

---

## Processing Concepts

**LLMProcessingJob**
: Audit record for each LLM processing stage on a PainPoint. One row per stage (`classify`, `theme`, `pattern`, `prd`). Tracks provider, model, tokens, cost, latency, errors, prompt_version, sentiment_raw, sentiment_provider.

**MultiProviderLLM (litellm)**
: Multi-provider LLM abstraction library. Fallback chain: OpenRouter → Gemini → Groq → Cerebras → Mistral → NVIDIA NIM. All provider routing decisions audited via `LLMProcessingJob.provider` + `model`.

**LLMWrapper**
: Thin wrapper around litellm that intercepts completion calls, records provider/model/tokens/cost/prompt_version before/after, returns (result, meta). Does not swallow exceptions — on failure, records job status=failed with best-effort meta, then re-raises.

**CrossSegmentPattern**
: Detected correlation of a theme across ≥2 segments. Output schema: `theme`, `segment_counts`, `insight`, `confidence`, `divergence`, `detected_at`, `period_start`, `period_end`, `segments_present`.

**Divergence**
: Operational measure of how differently segments experience the same theme. Defined as: ratio of complaint counts between segments for same theme+period (e.g., `bottom_count / elite_count`), plus qualitative `divergence` text describing where segments disagree or experience differently.

**PRD (Product Requirements Document)**
: Structured JSON specification synthesized from top-k pain points matching filters. Contains: `prd_title`, `problem_statement`, `proposed_solution`, `user_stories[]`, `requirements{functional,non_functional,regulatory}`, `data_model`, `metrics[]`, `risk_mitigations[]`, `timeline_months`, `team_composition[]`.

**HumanitarianDetail**
: 1:1 extension table for humanitarian sources (Talk to Loop, etc.). Fields: `admin1`, `admin2`, `admin3` (indexed), `sector` (enum), `urgency` (enum: low|medium|high|critical), `beneficiary_count`, `reporting_org`, `source_language`, `verified`, `pseudonymized_at`. Core filters are real columns, not JSON.

---

## API Concepts

**Pagination**
: Cursor-free offset/limit pagination. `limit` ∈ [1, 200], default 50. `offset` ≥ 0.

**Filtering**
: All list endpoints support `segment`, `domain`, `region`, `source`, `since`, `until` query params.

**Admin Endpoint**
: Endpoint requiring `X-Admin-Key` header (configured via `ADMIN_API_KEY` env). Not public. `ADMIN_API_KEY` must be ≥32 bytes random (`secrets.token_urlsafe(32)`). App hard-fails on startup if missing or too short. Comparison via `secrets.compare_digest()`. Rate-limited to 10 req/min/IP. No wildcard CORS on admin routes.

**Theme Autocomplete**
: `GET /api/v1/themes?q=prefix` — case-insensitive prefix search (LIKE 'pred%'), trimmed whitespace, limit 20, ordered by frequency. PRD endpoint validates exact match (case-insensitive), returns structured 400 with `known_themes` top 10 on unknown theme.

---

## Data & Privacy

**Sentiment Score**
: Continuous Float ∈ [-1.0, 1.0]. Normalized at ingestion via Pydantic `Field(ge=-1.0, le=1.0)`. Out-of-range → job failed with reason `out_of_range_sentiment` (not clamped). Raw provider output stored in `LLMProcessingJob.sentiment_raw` + `sentiment_provider` for audit.

**Prompt Versioning**
: All LLM prompts stored as `.j2` files under `app/llm/prompts/` with version suffix (e.g., `classify.v1.j2`, `classify.v2.j2`). Never overwrite. `LLMProcessingJob.prompt_version` records which version used. Loader validates name+version against whitelist in config. No client-supplied prompt version.

**Data Retention Policy**
: Per-source retention periods with legal basis. CFPB: 7 years (public record). HN: indefinite (CC0-compatible). Play Store: 3 years. Business RSS: 2 years. Humanitarian: per source agreement with pseudonymization at ingestion (hash author, drop precise location, keep admin1/admin2).