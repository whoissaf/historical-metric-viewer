# PRD & Technical Spec: Global Complaint Intelligence System (GCIS)

Status: ready-for-agent

## Vision

Build a multi-tier, global complaint intelligence platform that aggregates grassroots, product, and policy pain points across diverse socio-economic segments (Bottom, Middle, Elite) and global regions. Using multi-provider LLM processing (litellm), GCIS classifies complaints, extracts multi-segment patterns, and synthesizes structured Product Requirement Documents (PRDs) and technology solution recommendations for urgent global issues.

---

## Target Personas

1. **Policy Analyst & Social Impact Strategist (Bottom Focus)**
   - Needs visibility into grassroots complaints, humanitarian feedback, and consumer fraud patterns across global regions.
   - Goals: Identify urgent social/economic friction points to inform intervention and policy.

2. **Product Manager & Enterprise Builder (Middle Focus)**
   - Needs aggregated insights from SaaS reviews, App Store feedback, and tech developer forums (Hacker News).
   - Goals: Discover product gaps, market opportunities, and emerging software pain points.

3. **Global Market Researcher & Investor (Elite Focus)**
   - Needs high-level synthesis of inequality reports, macroeconomic indicators, and trade/regulatory shifts.
   - Goals: Detect cross-segment structural shifts and long-term economic trends.

---

## Problem Statement

Complaint and pain point data globally is highly fragmented across disparate channels (government databases, app stores, developer forums, research publications). Current solutions are either single-domain, regionally biased, or fail to cross-correlate grassroot economic struggles with product market gaps and macroeconomic policies.

---

## Solution

A modular, 3-layer architecture:
1. **Ingestion Layer**: Extensible connectors normalizing raw complaints into a unified `PainPoint` model with multi-segment, regional, and domain metadata.
2. **Processing Layer (LLM Pipeline)**: A multi-provider fallback engine (litellm) orchestrating segment classification, domain tagging, theme/sentiment extraction, cross-segment pattern detection, and automated PRD generation.
3. **Intelligence Layer**: Persistence via async SQLAlchemy/SQLite (PostgreSQL ready), RESTful endpoints for multi-segment filtering, cross-segment insights, and structured PRD generation.

---

## User Stories

1. As a system administrator, I want to execute CFPB ingestion, so that grassroots financial complaint data from North America is stored in the unified pain point schema.
2. As a system administrator, I want to run the Hacker News Algolia connector, so that tech professional complaints are ingested into the Middle segment database.
3. As a system administrator, I want to run the Google Play Store scraper connector, so that user reviews (stars 1-2) are captured for consumer product analysis.
4. As a system administrator, I want to execute business news/RSS ingestion, so that market and inequality reports are captured under the Elite segment.
5. As a data engineer, I want all scrapers to output normalized `PainPoint` objects with segment, region, and domain fields, so that the pipeline downstream receives a standardized payload.
6. As a product analyst, I want the LLM pipeline to automatically classify raw complaints by socio-economic segment (Bottom, Middle, Elite), domain, and sentiment, so that raw data is transformed into structured intelligence.
7. As an LLM pipeline manager, I want the multi-provider LLM (litellm) to seamlessly fallback across multiple providers (OpenRouter, Gemini, Groq, Cerebras, Mistral, NVIDIA NIM), so that LLM processing remains operational during provider downtime.
8. As a product manager, I want to query pain points filtered by segment, domain, region, and date range, so that I can inspect localized or sector-specific complaints.
9. As an executive decision-maker, I want to generate cross-segment intelligence reports, so that I can understand how grassroot complaints correlate with market and policy trends.
10. As a founder/builder, I want to request an automated PRD generation for a specific domain and segment filter, so that I receive a structured product spec outlining vision, user stories, requirements, and data model for high-priority pain points.
11. As an API consumer, I want a health check endpoint `/health` displaying DB engine status and active LLM model configuration, so that system readiness can be monitored.
12. As a system administrator, I want to trigger LLM batch processing via an admin-only endpoint, so that unprocessed pain points are classified and enriched without exposing the endpoint publicly.
13. As a compliance officer, I want a data retention and privacy policy covering PII in CFPB data and humanitarian sources, so that GCIS meets GDPR/CCPA and sector-specific requirements.
14. As a product manager, I want to autocomplete theme filters via `GET /api/v1/themes?q=prefix`, so that I can discover valid theme values for PRD generation.
15. As a system administrator, I want the app to hard-fail at startup if `ADMIN_API_KEY` is missing or too short, so that admin endpoints are never accidentally exposed.

---

## Functional Requirements

### Ingestion Layer (Connectors)
- **CFPB Connector (Phase 2)**: Query CFPB Consumer Complaint Database REST API (no auth required), parse output into `PainPoint` (`segment="bottom"`, `domain="finance"`).
- **Hacker News Algolia Connector (Phase 4)**: Fetch "Ask HN" and "Show HN" posts via Algolia REST API (no auth), parse into `PainPoint` (`segment="middle"`, `domain="technology"`).
- **Google Play Store Connector (Phase 5)**: Scrape 1-star and 2-star app reviews using `google-play-scraper`, parse into `PainPoint` (`segment="middle"`).
- **Elite Connector (Phase 6)**: Ingest RSS/HTML feeds from business news and global organizations (e.g. World Bank, Financial Times), parse into `PainPoint` (`segment="elite"`).
- **Reddit Connector**: **DISABLED** — RSS feeds return 404 since 2025, JSON endpoints return 403. Kept in codebase for reference only; not scheduled.

### Processing Layer (LLM via litellm)
- Enforce fallback chain: OpenRouter → Gemini → Groq → Cerebras → Mistral → NVIDIA NIM.
- **Classification Task**: Assign `segment` (bottom | middle | elite), `domain` (closed enum), and sentiment score.
- **Theme Extraction Task**: Extract recurring theme labels (free-text, validated against DB) from complaint text.
- **Pattern Detection Task**: Identify recurring themes across multiple segments and regions (operational definition in [Cross-Segment Pattern Detection](#cross-segment-pattern-detection-operational-definition)).
- **PRD Synthesizer Task**: Produce structured JSON PRDs containing problem statement, solution concept, user stories, target architecture, and success metrics.

### Intelligence & API Layer
- `GET /api/v1/pain-points`: List, filter, and paginate ingested complaints.
- `GET /api/v1/intelligence/insights`: Retrieve cross-segment trend analysis and pattern summaries.
- `POST /api/v1/prd/generate`: Trigger LLM PRD synthesis given domain, segment, region, and optional theme filters.
- `GET /api/v1/themes`: Autocomplete theme search (prefix match, case-insensitive, limit 20, ordered by frequency).
- `POST /api/v1/admin/llm/process`: **Admin-only** — trigger LLM batch processing for unprocessed pain points.
- `POST /api/v1/admin/intelligence/detect-patterns`: **Admin-only** — trigger cross-segment pattern detection on-demand.
- `DELETE /api/v1/admin/pain-points/{id}`: **Admin-only** — delete a pain point (right to deletion).
- `GET /health`: Monitor system health and LLM provider configuration.

---

## Non-Functional Requirements

- **Global Readiness**: All timestamps stored in UTC (`created_utc`), regions encoded in ISO 3166-1 alpha-2 codes (e.g. `US`, `GB`, `DE`, `GLOBAL`).
- **Modularity & Scalability**: Scraper base interface enforcing clean plug-and-play connector design. Database operations fully asynchronous using SQLAlchemy 2.0 + `aiosqlite` (driver interchangeable with `asyncpg`).
- **Resilience**: Rate limiting, retry mechanisms, and LLM provider fallback logic.
- **Extensibility**: Non-breaking REST API design using Pydantic v2 schemas.
- **Data Privacy & Retention**: See [Data Retention & Privacy Policy](#data-retention--privacy-policy).
- **Admin Security**: `ADMIN_API_KEY` ≥32 bytes random; app hard-fails on startup if missing/short; constant-time comparison; rate-limited to 10 req/min/IP; no wildcard CORS on admin routes.

---

## Architecture

```
+-------------------------------------------------------------------------------+
|                             LAPIS 1: INGESTION                                |
|  +--------------------+  +--------------------+  +-------------------------+  |
|  |  CFPB REST API     |  | HN Algolia API     |  | Google Play Scraper     |  |
|  |  (Bottom Segment)  |  | (Middle Segment)   |  | (Middle Segment)        |  |
|  +---------+----------+  +---------+----------+  +------------+------------+  |
|            |                       |                          |               |
|            +-----------------------+--------------------------+               |
|                                    v                                          |
|                          Unified PainPoint Model                              |
+------------------------------------+------------------------------------------+
                                     |
                                     v
+------------------------------------+------------------------------------------+
|                             LAPIS 2: PROCESSING                               |
|                     LLM Engine via multi-provider LLM (litellm)               |
|       (OpenRouter -> Gemini -> Groq -> Cerebras -> Mistral -> NVIDIA NIM)    |
|                                                                               |
|   - Segment & Domain Classifier   - Cross-Segment Pattern Detector            |
|   - Sentiment & Theme Extractor   - Automated PRD Synthesizer                 |
+------------------------------------+------------------------------------------+
                                     |
                                     v
+------------------------------------+------------------------------------------+
|                            LAPIS 3: INTELLIGENCE                              |
|           Async SQLAlchemy 2.0 + SQLite (PostgreSQL Ready Data Layer)          |
|                                                                               |
|  +------------------------+  +------------------------+  +-----------------+  |
|  | GET /api/v1/pain-points|  | GET /intelligence/     |  | POST /prd/      |  |
|  | (Filtering & Listing)  |  | insights               |  | generate        |  |
|  +------------------------+  +------------------------+  +-----------------+  |
|  | GET /api/v1/themes     |  | POST /api/v1/admin/llm/process|  | (Admin only)    |  |
|  +------------------------+  +------------------------+  +-----------------+  |
+-------------------------------------------------------------------------------+
```

---

## Data Model

### Domain Taxonomy (Canonical English Enum)

```python
# app/config.py
DOMAIN_TAXONOMY = [
    "finance",
    "technology",
    "health",
    "public_services",
    "food_security",
    "disaster",
    "education",
    "labor",
    "housing",
    "other",
]

# Indonesian aliases accepted at API boundary only
DOMAIN_ALIASES_ID = {
    "keuangan": "finance",
    "teknologi": "technology",
    "kesehatan": "health",
    "birokrasi": "public_services",
    "pangan": "food_security",
    "bencana": "disaster",
    "pendidikan": "education",
    "tenaga_kerja": "labor",
    "perumahan": "housing",
}
```

### Pydantic Base Model (`PainPoint`)

```python
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

SegmentType = Literal["bottom", "middle", "elite"]
DomainType = Literal[
    "finance", "technology", "health", "public_services",
    "food_security", "disaster", "education", "labor", "housing", "other"
]
LLMStatusType = Literal["pending", "processing", "completed", "failed"]

class PainPoint(BaseModel):
    source: str = Field(..., description="cfpb | hn_algolia | playstore | rss_elite | ...")
    source_id: str = Field(..., description="Unique ID from source")
    segment: SegmentType = Field(default="middle", description="bottom | middle | elite")
    region: str = Field(default="GLOBAL", description="ISO country code or GLOBAL")
    domain: DomainType = Field(default="other", description="Closed enum: finance, technology, health, ...")
    title: str = ""
    body: str = ""
    url: str = ""
    score: int = 0
    num_comments: int = 0
    created_utc: datetime
    author: str | None = None
    dedup_hash: str | None = Field(default=None, description="SHA-256 of normalized title+body for cross-source dedup")
    llm_status: LLMStatusType = Field(default="pending", description="LLM processing pipeline status")
```

### SQLAlchemy ORM Models

#### `PainPointDB`

- `id`: Integer (Primary Key, Auto-increment)
- `source`: String(50), indexed
- `source_id`: String(255), unique index with `source`
- `segment`: String(20), indexed
- `region`: String(10), indexed
- `domain`: String(50), indexed
- `title`: String(500)
- `body`: Text
- `url`: String(1000)
- `score`: Integer
- `num_comments`: Integer
- `created_utc`: DateTime(timezone=True)
- `author`: String(255), nullable
- `dedup_hash`: String(64), indexed, nullable (SHA-256 hex)
- `llm_status`: String(20), indexed, default "pending" (enum: pending, processing, completed, failed)
- `ingested_at`: DateTime(timezone=True), default UTC now
- `sentiment_score`: Float, nullable
- `extracted_themes`: JSON / Text, nullable (list of theme strings)

#### `LLMProcessingJob`

- `id`: Integer (Primary Key, Auto-increment)
- `pain_point_id`: Integer, Foreign Key to `PainPointDB.id`, indexed
- `stage`: String(20), not null (enum: `classify`, `theme`, `pattern`, `prd`)
- `status`: String(20), not null (enum: `pending`, `running`, `completed`, `failed`)
- `provider`: String(50), not null (e.g., `openrouter`, `gemini`, `groq`, `cerebras`, `mistral`, `nvidia_nim`)
- `model`: String(100), not null (e.g., `gpt-4o-mini`, `gemini-1.5-flash`, `llama-3.1-70b`)
- `prompt_version`: String(50), not null (e.g., `classify.v1`, `prd.v2`)
- `started_at`: DateTime(timezone=True), not null
- `finished_at`: DateTime(timezone=True), nullable
- `error`: Text, nullable
- `tokens_in`: Integer, nullable
- `tokens_out`: Integer, nullable
- `cost_usd`: Float, nullable
- `sentiment_raw`: String, nullable (raw provider sentiment output for audit)
- `sentiment_provider`: String, nullable (provider that produced sentiment)
- Unique index on `(pain_point_id, stage)` to prevent duplicate jobs

#### `CrossSegmentPattern`

- `id`: Integer (Primary Key, Auto-increment)
- `theme`: String(200), not null, indexed
- `segment_counts`: JSON, not null (e.g., `{"bottom": 349, "middle": 87, "elite": 12}`)
- `segment_ratios`: JSON, not null (pairwise ratios: `bottom_vs_middle`, `bottom_vs_elite`, `middle_vs_elite`)
- `segments_present`: JSON array, not null, indexed (e.g., `["bottom", "middle"]`) — for fast filtering
- `insight`: Text, not null
- `confidence`: Float, not null (0.0–1.0)
- `divergence`: Text, not null (qualitative description of where segments disagree)
- `period_start`: DateTime(timezone=True), not null
- `period_end`: DateTime(timezone=True), not null
- `detected_at`: DateTime(timezone=True), default UTC now
- Index on `(theme, period_start, period_end)`

#### `HumanitarianDetail` (1:1 with `PainPointDB` for humanitarian sources)

- `pain_point_id`: Integer, Primary Key, Foreign Key to `PainPointDB.id`
- `admin1`: String(100), indexed (e.g., province/state)
- `admin2`: String(100), indexed (e.g., district/county)
- `admin3`: String(100), nullable, indexed (e.g., sub-district)
- `sector`: String(50), indexed (enum: `food_security`, `health`, `wash`, `shelter`, `protection`, `education`, `livelihood`, `other`)
- `urgency`: String(20), indexed (enum: `low`, `medium`, `high`, `critical`)
- `beneficiary_count`: Integer, nullable
- `reporting_org`: String(200), nullable
- `source_language`: String(10), nullable (ISO 639-1)
- `verified`: Boolean, default False
- `pseudonymized_at`: DateTime(timezone=True), not null
- `source_meta`: JSON, nullable (truly optional non-queried fields only)

#### `AdminAuditLog`

- `id`: Integer (Primary Key, Auto-increment)
- `action`: String(100), not null (e.g., `llm_process_trigger`, `pattern_detect_trigger`, `pain_point_delete`)
- `endpoint`: String(200), not null
- `ip`: String(45), not null
- `timestamp`: DateTime(timezone=True), not null
- `payload_hash`: String(64), nullable (SHA-256 of request body)
- `success`: Boolean, not null
- `error`: Text, nullable

---

## Sequence Diagram: Scrape → LLM → PRD Flow

```mermaid
sequenceDiagram
    autonumber
    actor User as System Admin / Scheduler
    participant CLI as Ingestion Script
    participant API as FastAPI App
    participant DB as SQLite/PostgreSQL
    participant LLM as litellm (Multi-Provider)
    participant PRD as PRD Generator

    Note over User, PRD: Phase 1: Ingestion (Scheduled / Manual Trigger)
    User->>CLI: Run scraper (e.g. `python -m scripts.run_cfpb`)
    CLI->>External: HTTP GET CFPB / HN / Playstore / RSS
    External-->>CLI: Raw JSON / RSS / HTML
    CLI->>CLI: Parse & normalize to PainPoint[] (compute dedup_hash)
    CLI->>DB: Bulk INSERT (upsert on source+source_id)
    DB-->>CLI: Commit OK

    Note over User, PRD: Phase 2: LLM Processing (Background Worker / Batch Job)
    User->>API: POST /api/v1/admin/llm/process {batch_size, filters} (X-Admin-Key required)
    API->>DB: SELECT * FROM pain_points WHERE llm_status = 'pending' LIMIT N
    DB-->>API: Unprocessed PainPoint[]
    loop For each PainPoint batch
        API->>DB: INSERT LLMProcessingJob(stage='classify', status='running', provider=..., model=..., prompt_version='classify.v1')
        API->>LLM: Classify via FreeLLMWrapper (segment, domain, sentiment, themes)
        LLM-->>API: (ClassificationResult, meta{provider, model, tokens_in, tokens_out, cost_usd})
        API->>DB: UPDATE pain_point SET segment=?, domain=?, sentiment_score=?, extracted_themes=?, llm_status='processing'
        API->>DB: UPDATE LLMProcessingJob SET status='completed', finished_at=..., tokens_in=..., tokens_out=..., cost_usd=..., sentiment_raw=..., sentiment_provider=...
        
        API->>DB: INSERT LLMProcessingJob(stage='theme', status='running', provider=..., model=..., prompt_version='theme.v1')
        API->>LLM: Extract themes (if not done in classify)
        LLM-->>API: (ThemesResult, meta)
        API->>DB: UPDATE pain_point SET extracted_themes=?
        API->>DB: UPDATE LLMProcessingJob SET status='completed', ...
    end
    API->>DB: UPDATE pain_points SET llm_status='completed' WHERE id IN (...)
    DB-->>API: Commit OK

    Note over User, PRD: Phase 3: Cross-Segment Pattern Detection (Periodic / On-Demand)
    User->>API: POST /api/v1/admin/intelligence/detect-patterns (or scheduled cron)
    API->>DB: SELECT theme, segment, COUNT(*) FROM pain_points WHERE llm_status='completed' GROUP BY theme, segment
    API->>LLM: Analyze cross-segment theme matrix → insights (via FreeLLMWrapper)
    LLM-->>API: CrossSegmentPattern[]
    API->>DB: INSERT INTO cross_segment_patterns (theme, segment_counts, segment_ratios, segments_present, insight, confidence, divergence, period_start, period_end)

    Note over User, PRD: Phase 4: PRD Generation (On-Demand)
    User->>API: POST /api/v1/prd/generate {segment, domain, region, top_k, theme?}
    API->>DB: SELECT * FROM pain_points WHERE segment=? AND domain=? AND region=? AND (theme=? OR theme IS NULL) ORDER BY score DESC LIMIT top_k
    DB-->>API: Relevant PainPoint[]
    API->>LLM: Synthesize PRD via FreeLLMWrapper (prompt_version='prd.v1')
    LLM-->>API: Structured PRD JSON
    API-->>User: {prd_title, problem_statement, proposed_solution, user_stories, requirements, data_model, metrics}
```

---

## Data Source → Segment & Domain Mapping

| Source | Connector | Segment | Default Domain(s) | Region Coverage | Auth Required | Status |
|--------|-----------|---------|-------------------|-----------------|---------------|--------|
| CFPB Consumer Complaint DB | REST API | `bottom` | `finance`, `banking`, `lending`, `credit_card` | `US` (primary), expandable | No | Active |
| Hacker News (Ask/Show HN) | Algolia API | `middle` | `technology`, `saas`, `developer_tools`, `ai_ml` | `GLOBAL` | No | Active |
| Google Play Store | `google-play-scraper` | `middle` | `mobile_apps`, `fintech_apps`, `health_apps`, `productivity` | `GLOBAL` (per app) | No | Active |
| Reddit (r/SomebodyMakeThis, r/AppIdeas, etc.) | RSS / OAuth | `middle` | `technology`, `saas`, `consumer_products` | `GLOBAL` | Optional (OAuth for richer data) | **Disabled** (RSS 404, JSON 403 since 2025) |
| Business News RSS (FT, WSJ, World Bank, IMF) | `feedparser` | `elite` | `macroeconomics`, `policy`, `trade`, `inequality` | `GLOBAL` | No | Active |
| G2 / Capterra / TrustRadius (future) | REST / Scraper | `middle` / `elite` | `saas`, `enterprise_software` | `GLOBAL` | API Key | Planned |
| Twitter / X (future) | API v2 | `middle` / `bottom` | `technology`, `policy`, `consumer` | `GLOBAL` | API Key | Planned |
| App Store (iOS) (future) | RSS / Scraper | `middle` | `mobile_apps`, `fintech_apps` | `GLOBAL` | No | Planned |
| Humanitarian (Talk to Loop, etc.) | Custom | `bottom` | `food_security`, `health`, `wash`, `shelter` | Per source | Per source | Planned |

---

## API Contracts with Examples

### 1. Health Check
`GET /health`

**Request:**
```http
GET /health HTTP/1.1
Host: localhost:8000
```

**Response (200 OK):**
```json
{
  "status": "ok",
  "llm_model": "gpt-4o-mini",
  "db": "sqlite",
  "llm_providers": ["openrouter", "gemini", "groq", "cerebras", "mistral", "nvidia_nim"],
  "version": "0.1.0"
}
```

---

### 2. List Pain Points
`GET /api/v1/pain-points`

**Query Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `segment` | `enum[bottom,middle,elite]` | — | Filter by socio-economic segment |
| `domain` | `enum[finance,technology,health,public_services,food_security,disaster,education,labor,housing,other]` | — | Filter by canonical domain |
| `region` | `string` | — | ISO 3166-1 alpha-2 code (e.g. `US`, `ID`, `GLOBAL`) |
| `source` | `string` | — | Filter by source (`cfpb`, `hn_algolia`, `playstore`, `rss_elite`) |
| `llm_status` | `enum[pending,processing,completed,failed]` | — | Filter by LLM processing status |
| `limit` | `integer` | `50` | Max items (1–200) |
| `offset` | `integer` | `0` | Pagination offset |
| `since` | `datetime` (ISO 8601) | — | Filter `created_utc` >= value |
| `until` | `datetime` (ISO 8601) | — | Filter `created_utc` <= value |

**Request:**
```http
GET /api/v1/pain-points?segment=bottom&domain=finance&region=US&limit=20&offset=0 HTTP/1.1
Host: localhost:8000
Accept: application/json
```

**Response (200 OK):**
```json
{
  "total": 1247,
  "limit": 20,
  "offset": 0,
  "items": [
    {
      "id": 1,
      "source": "cfpb",
      "source_id": "4567890",
      "segment": "bottom",
      "region": "US",
      "domain": "finance",
      "title": "Unauthorized charges on my credit card",
      "body": "I noticed several charges from a merchant I never authorized...",
      "url": "https://www.consumerfinance.gov/complaint/4567890/",
      "score": 0,
      "num_comments": 0,
      "created_utc": "2025-11-15T14:32:00Z",
      "author": null,
      "dedup_hash": "a1b2c3d4e5f6...",
      "llm_status": "completed",
      "ingested_at": "2025-11-16T02:10:00Z",
      "sentiment_score": -0.72,
      "extracted_themes": ["unauthorized_charges", "billing_dispute", "fraud"]
    },
    {
      "id": 2,
      "source": "cfpb",
      "source_id": "4567891",
      "segment": "bottom",
      "region": "US",
      "domain": "finance",
      "title": "Payday loan debt trap",
      "body": "Took out a $500 payday loan, now owe $2,000 in fees...",
      "url": "https://www.consumerfinance.gov/complaint/4567891/",
      "score": 0,
      "num_comments": 0,
      "created_utc": "2025-11-14T09:15:00Z",
      "author": null,
      "dedup_hash": "f6e5d4c3b2a1...",
      "llm_status": "completed",
      "ingested_at": "2025-11-16T02:10:00Z",
      "sentiment_score": -0.89,
      "extracted_themes": ["predatory_lending", "debt_cycle", "high_interest"]
    }
  ]
}
```

**Error Response (400 Bad Request):**
```json
{
  "detail": "Invalid domain value: 'keuangan'. Must be one of: finance, technology, health, public_services, food_security, disaster, education, labor, housing, other"
}
```

---

### 3. Intelligence Insights
`GET /api/v1/intelligence/insights`

**Query Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `segment` | `enum[bottom,middle,elite]` | — | Filter by segment |
| `domain` | `enum[...]` | — | Filter by domain |
| `region` | `string` | — | ISO country code |
| `days` | `integer` | `30` | Lookback window in days |

**Request:**
```http
GET /api/v1/intelligence/insights?segment=bottom&domain=finance&region=US&days=30 HTTP/1.1
Host: localhost:8000
Accept: application/json
```

**Response (200 OK):**
```json
{
  "summary": "In the last 30 days, 1,247 financial complaints from US consumers in the Bottom segment were ingested. Top themes: unauthorized charges (34%), predatory lending (28%), debt collection harassment (19%), credit reporting errors (12%), mortgage servicing (7%).",
  "period": {
    "from": "2025-10-17T00:00:00Z",
    "to": "2025-11-16T00:00:00Z"
  },
  "sample_count": 1247,
  "top_domains": [
    {"domain": "finance", "count": 1247},
    {"domain": "banking", "count": 523},
    {"domain": "lending", "count": 389}
  ],
  "patterns": [
    {
      "theme": "unauthorized_charges",
      "count": 424,
      "avg_sentiment": -0.71,
      "trend": "increasing",
      "related_sources": ["cfpb", "reddit"]
    },
    {
      "theme": "predatory_lending",
      "count": 349,
      "avg_sentiment": -0.85,
      "trend": "stable",
      "related_sources": ["cfpb", "hn_algolia"]
    },
    {
      "theme": "debt_collection_harassment",
      "count": 237,
      "avg_sentiment": -0.78,
      "trend": "decreasing",
      "related_sources": ["cfpb"]
    }
  ],
  "cross_segment_correlations": [
    {
      "theme": "high_interest_rates",
      "bottom_count": 349,
      "middle_count": 87,
      "elite_count": 12,
      "insight": "Rising interest rates impact Bottom segment disproportionately (4x), but Middle segment SaaS founders also report fundraising difficulty."
    }
  ]
}
```

---

### 4. Theme Autocomplete
`GET /api/v1/themes`

**Query Parameters:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `q` | `string` | — | Prefix to search (case-insensitive, trimmed) |
| `limit` | `integer` | `20` | Max results (1–50) |
| `segment` | `enum[bottom,middle,elite]` | — | Optional segment filter |
| `domain` | `enum[...]` | — | Optional domain filter |

**Request:**
```http
GET /api/v1/themes?q=pred&limit=10 HTTP/1.1
Host: localhost:8000
Accept: application/json
```

**Response (200 OK):**
```json
{
  "themes": [
    {"theme": "predatory_lending", "count": 349},
    {"theme": "predatory_pricing", "count": 12},
    {"theme": "predictive_maintenance_failure", "count": 5}
  ]
}
```

---

### 5. Generate PRD
`POST /api/v1/prd/generate`

**Request Body:**
```json
{
  "segment": "bottom",
  "domain": "finance",
  "region": "US",
  "top_k": 50,
  "theme": "predatory_lending",
  "include_cross_segment": true,
  "language": "en"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `segment` | `enum[bottom,middle,elite]` | Yes | Target segment |
| `domain` | `enum[finance,technology,...]` | Yes | Canonical domain |
| `region` | `string` | Yes | ISO 3166-1 alpha-2 or `GLOBAL` |
| `top_k` | `integer` | Yes | Number of top pain points to include (1–200) |
| `theme` | `string` | No | Specific theme filter (validated against extracted themes in DB) |
| `include_cross_segment` | `boolean` | No (default: true) | Include cross-segment references |
| `language` | `enum[en,id]` | No (default: en) | Output language |

**Request:**
```http
POST /api/v1/prd/generate HTTP/1.1
Host: localhost:8000
Content-Type: application/json
Accept: application/json

{
  "segment": "bottom",
  "domain": "finance",
  "region": "US",
  "top_k": 50,
  "theme": "predatory_lending",
  "include_cross_segment": true,
  "language": "en"
}
```

**Response (200 OK):**
```json
{
  "prd_title": "Predatory Lending Shield: Automated Payday Loan Alternative for Low-Income US Households",
  "generated_at": "2025-11-16T03:45:12Z",
  "filters": {
    "segment": "bottom",
    "domain": "finance",
    "region": "US",
    "theme": "predatory_lending",
    "source_count": 50,
    "cross_segment_refs": 12
  },
  "problem_statement": "Low-income US households (Bottom segment) face systemic predatory lending through payday loans with APRs of 300-600%. CFPB data shows 349 complaints in the last 30 days alone. Borrowers enter debt cycles averaging $2,000 owed on $500 principal. Cross-segment analysis reveals Middle segment fintech founders also struggle to serve this demographic due to regulatory complexity and credit risk modeling.",
  "proposed_solution": "A B2B2C embedded finance platform that partners with employers and credit unions to offer earned wage access (EWA) and micro-installment loans at <36% APR, with automated underwriting using alternative data (employment, cash flow, utility payments). Includes financial literacy module and credit-building reporting.",
  "user_stories": [
    "As a hourly worker living paycheck-to-paycheck, I want to access my earned wages before payday without fees, so that I can cover emergency expenses without payday loans.",
    "As a credit union manager, I want to offer small-dollar loans to members with thin credit files using alternative underwriting, so that I can serve the underserved profitably.",
    "As an employer HR director, I want to provide earned wage access as a benefit, so that I reduce employee financial stress and improve retention.",
    "As a regulator, I want transparency on APR, fees, and borrower outcomes, so that I can verify consumer protection compliance."
  ],
  "requirements": {
    "functional": [
      "Real-time earned wage calculation via payroll API integration",
      "Automated underwriting engine using alternative data (banking, employment, utilities)",
      "Loan origination with configurable APR caps (default 36%)",
      "Installment repayment scheduling with automatic payroll deduction option",
      "Credit bureau reporting for on-time payments (credit building)",
      "Financial literacy content delivery (in-app, SMS, email)",
      "CFPB/Reg Z compliance dashboard for regulators"
    ],
    "non_functional": [
      "Sub-second wage access approval (p99 < 500ms)",
      "99.9% uptime for payroll integrations",
      "SOC 2 Type II / PCI DSS compliant",
      "End-to-end encryption for PII and financial data",
      "Horizontal scaling to 1M+ active users"
    ],
    "regulatory": [
      "State lending license compliance (50 states)",
      "CFPB Regulation Z (TILA) disclosure requirements",
      "EWA state law variations (CA, NY, NJ, etc.)",
      "Fair Lending / ECOA adherence"
    ]
  },
  "data_model": {
    "entities": [
      "User (borrower): id, kyc_status, employment_verification, cash_flow_profile, credit_score_alternative",
      "Employer: id, payroll_api_config, earnings_cycle, partnership_terms",
      "Loan: id, user_id, principal, apr, term_weeks, repayment_schedule, status, credit_bureau_reported",
      "Repayment: id, loan_id, amount, due_date, paid_date, method, status",
      "FinancialLiteracyModule: id, user_id, lesson_id, completed_at, quiz_score"
    ],
    "relationships": "User 1:N Loan, Loan 1:N Repayment, Employer 1:N User, User 1:N FinancialLiteracyModule"
  },
  "metrics": [
    {"name": "Payday loan displacement rate", "target": ">40% of eligible users switch from payday loans within 6 months"},
    {"name": "Average APR vs payday benchmark", "target": "<36% APR vs 300-600% payday"},
    {"name": "Default rate", "target": "<8% (vs 15-20% payday)"},
    {"name": "Credit score improvement", "target": "+30 points median at 12 months for borrowers with thin files"},
    {"name": "User retention (90-day)", "target": ">65%"},
    {"name": "Regulatory compliance score", "target": "100% automated compliance checks pass"}
  ],
  "risk_mitigations": [
    "Partner with FDIC-insured banks for lending capacity (rent-a-charter model)",
    "Build state-by-state compliance engine with legal review workflow",
    "Implement responsible lending guardrails: max loan-to-income ratio, cooling-off periods",
    "Establish borrower hardship program with flexible restructuring"
  ],
  "estimated_timeline_months": 9,
  "team_composition": [
    "1 Product Manager (fintech/compliance experience)",
    "2 Backend Engineers (Python/FastAPI, async SQLAlchemy)",
    "1 ML Engineer (alternative credit scoring)",
    "1 Compliance/Regulatory Counsel (part-time)",
    "1 DevOps/SRE (PCI/SOC2)",
    "1 Designer (accessibility-first, low-literacy UX)"
  ]
}
```

**Error Response (422 Unprocessable Entity) — Unknown Theme:**
```json
{
  "error": "unknown_theme",
  "message": "Theme 'unknown_theme' not found in extracted themes for given filters",
  "known_themes": [
    "predatory_lending",
    "unauthorized_charges",
    "debt_collection_harassment",
    "credit_reporting_errors",
    "mortgage_servicing",
    "high_interest_rates",
    "loan_denial",
    "fee_transparency",
    "debt_settlement_scams",
    "overdraft_fees"
  ]
}
```

---

### 6. Trigger LLM Processing (Batch) — **Admin Only**
`POST /api/v1/admin/llm/process`

Requires header: `X-Admin-Key: <ADMIN_API_KEY>`

**Request Body:**
```json
{
  "batch_size": 100,
  "filters": {
    "segment": "middle",
    "domain": "technology",
    "llm_status": "pending"
  }
}
```

**Response (202 Accepted):**
```json
{
  "status": "accepted",
  "job_id": "llm-batch-20251116-034512",
  "estimated_items": 87,
  "message": "LLM processing job queued. Check /api/v1/admin/llm/jobs/{job_id} for status."
}
```

**Error Response (401 Unauthorized):**
```json
{
  "detail": "Invalid or missing X-Admin-Key header"
}
```

---

### 7. Trigger Pattern Detection — **Admin Only**
`POST /api/v1/admin/intelligence/detect-patterns`

Requires header: `X-Admin-Key: <ADMIN_API_KEY>`

**Request Body:**
```json
{
  "period_days": 30,
  "min_count_per_segment": 3,
  "divergence_threshold": 5.0
}
```

**Response (202 Accepted):**
```json
{
  "status": "accepted",
  "job_id": "pattern-detect-20251116-040000",
  "message": "Pattern detection job queued."
}
```

---

### 8. Delete Pain Point (Right to Deletion) — **Admin Only**
`DELETE /api/v1/admin/pain-points/{id}`

Requires header: `X-Admin-Key: <ADMIN_API_KEY>`

**Response (200 OK):**
```json
{
  "status": "deleted",
  "id": 123
}
```

---

## Cross-Segment Pattern Detection — Operational Definition

### Query
```sql
SELECT
    pp.extracted_themes->>0 AS theme,
    pp.segment,
    COUNT(*) AS count,
    AVG(pp.sentiment_score) AS avg_sentiment
FROM pain_points pp
WHERE pp.llm_status = 'completed'
  AND pp.extracted_themes IS NOT NULL
  AND jsonb_array_length(pp.extracted_themes) > 0
  AND pp.created_utc >= NOW() - INTERVAL '30 days'
GROUP BY theme, pp.segment
HAVING COUNT(*) >= 3  -- minimum threshold per segment
ORDER BY theme, count DESC;
```

### Prompt Structure (FreeLLM)
```python
SYSTEM_PROMPT = """You are a cross-segment pattern analyst. Given a theme×segment matrix with counts and average sentiment, identify correlations, divergences, and structural insights. Output JSON only."""

USER_PROMPT_TEMPLATE = """Theme-segment matrix (last 30 days):
{theme_segment_matrix}

For each theme appearing in ≥2 segments, produce:
{
  "theme": "string",
  "segment_counts": {"bottom": int, "middle": int, "elite": int},
  "insight": "string - specific, actionable, cites counts",
  "confidence": float 0-1,
  "divergence": "string - where segments disagree or experience differently"
}"""
```

### Divergence Calculation (ADR 0003)
For each theme+period, compute pairwise segment count ratios:
- `bottom_vs_middle = bottom_count / max(middle_count, 1)`
- `bottom_vs_elite = bottom_count / max(elite_count, 1)`
- `middle_vs_elite = middle_count / max(elite_count, 1)`

Significant divergence if any ratio > `settings.divergence_ratio_threshold` (default 5.0) or < 1/threshold.

### Output Schema (`CrossSegmentPattern`)
```python
class CrossSegmentPattern(BaseModel):
    theme: str
    segment_counts: dict[str, int]  # {"bottom": 349, "middle": 87, "elite": 12}
    segment_ratios: dict[str, float]  # {"bottom_vs_middle": 4.0, "bottom_vs_elite": 29.1, "middle_vs_elite": 7.3}
    segments_present: list[str]  # ["bottom", "middle", "elite"]
    insight: str
    confidence: float  # 0.0 - 1.0
    divergence: str  # qualitative description
    period_start: datetime
    period_end: datetime
    detected_at: datetime
```

### Storage
Persisted to `cross_segment_patterns` table with TTL of 24 hours (refreshed by scheduled job or on-demand via admin endpoint). Indexed on `theme`, `period_start`, `period_end`, and `segments_present` (GIN array index).

---

## FreeLLM Integration — Code Examples

### LLMWrapper (`app/llm/llm_wrapper.py`)
```python
from dataclasses import dataclass
from typing import Any
import litellm
from litellm import acompletion
from pydantic import BaseModel

# NOTE: freelm is not a published library as of this writing. The wrapper below
# uses litellm (https://github.com/BerriAI/litellm) as the multi-provider fallback
# engine with the same interface. Replace with freelm when/if it becomes available.

@dataclass
class LLMMeta:
    provider: str
    model: str
    tokens_in: int
    tokens_out: int
    cost_usd: float

class LLMWrapper:
    """Thin wrapper around litellm that captures provider/model/tokens/cost metadata
    for LLMProcessingJob audit fields. Implements OpenRouter->Gemini->Groq->Cerebras->
    Mistral->NVIDIA NIM fallback chain."""
    
    FALLBACK_MODELS = [
        "openrouter/gpt-4o-mini",
        "gemini/gemini-1.5-flash",
        "groq/llama-3.1-70b-versatile",
        "cerebras/llama-3.1-70b",
        "mistral/mistral-large-latest",
        "nvidia_nim/meta/llama-3.1-70b-instruct",
    ]
    
    # Map model prefixes/substrings to canonical provider names
    PROVIDER_MAP = {
        "openrouter/": "openrouter",
        "gemini/": "gemini",
        "groq/": "groq",
        "cerebras/": "cerebras",
        "mistral/": "mistral",
        "nvidia_nim/": "nvidia_nim",
        # Fallback for models without explicit provider prefix
        "gpt-": "openai",
        "claude-": "anthropic",
        "gemini-": "gemini",
        "llama-": "meta",
        "mistral-": "mistral",
    }
    
    def __init__(self, settings):
        self.settings = settings
        self._configure_litellm()
    
    def _configure_litellm(self):
        # litellm reads API keys from environment variables automatically
        litellm.num_retries = 2
        litellm.request_timeout = 30
    
    def _resolve_provider(self, model: str) -> str | None:
        """Resolve canonical provider name from model string."""
        for prefix, provider in self.PROVIDER_MAP.items():
            if model.startswith(prefix) or prefix in model:
                return provider
        return None
    
    async def chat_completion(
        self,
        messages: list[dict],
        response_model: type[BaseModel],
        temperature: float = 0.1
    ) -> tuple[Any, LLMMeta]:
        """
        Execute chat completion with structured output (via instructor-style parsing)
        and return both the parsed result and audit metadata.
        """
        last_error = None
        
        for model in self.FALLBACK_MODELS:
            try:
                # Use litellm async completion with Pydantic response_model via json schema
                schema = response_model.model_json_schema()
                response = await acompletion(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    response_format={"type": "json_schema", "json_schema": {"name": response_model.__name__, "schema": schema}},
                )
                
                # Parse structured output
                content = response.choices[0].message.content
                result = response_model.model_validate_json(content)
                
                # Extract usage metadata for audit fields
                usage = response.usage
                # Use public API for cost; fallback to 0.0 on failure
                try:
                    cost_usd = litellm.completion_cost(response)
                except Exception:
                    cost_usd = 0.0
                
                meta = LLMMeta(
                    provider=self._resolve_provider(model),
                    model=model,
                    tokens_in=usage.prompt_tokens if usage else 0,
                    tokens_out=usage.completion_tokens if usage else 0,
                    cost_usd=cost_usd,
                )
                return result, meta
                
            except Exception as e:
                last_error = e
                # Manual fallback: try next model in FALLBACK_MODELS
                continue
        
        # All providers failed - record failure and re-raise
        raise RuntimeError(f"All LLM providers failed. Last error: {last_error}") from last_error
```

### Configuration (`app/llm/llm_client.py`)
```python
from app.llm.llm_wrapper import LLMWrapper
from app.config import settings

_llm_wrapper: LLMWrapper | None = None

def get_llm_wrapper() -> LLMWrapper:
    global _llm_wrapper
    if _llm_wrapper is None:
        _llm_wrapper = LLMWrapper(settings)
    return _llm_wrapper
```

### Classification Task (`app/llm/tasks/classify.py`)
```python
from pydantic import BaseModel, Field
from app.llm.llm_client import get_llm_wrapper

# Prompt loaded from app/llm/prompts/classify.v1.j2
CLASSIFY_PROMPT = """Classify this complaint:
Title: {title}
Body: {body}
Source: {source}
Region: {region}

Return JSON only:
{
  "segment": "bottom|middle|elite",
  "domain": "finance|technology|health|public_services|food_security|disaster|education|labor|housing|other",
  "sentiment_score": -1.0 to 1.0,
  "themes": ["theme1", "theme2", ...]
}"""

class ClassificationResult(BaseModel):
    segment: Literal["bottom", "middle", "elite"]
    domain: Literal[
        "finance", "technology", "health", "public_services",
        "food_security", "disaster", "education", "labor", "housing", "other"
    ]
    sentiment_score: float = Field(ge=-1.0, le=1.0)
    themes: list[str]

async def classify_pain_point(pain_point: PainPoint) -> tuple[ClassificationResult, LLMMeta]:
    wrapper = get_llm_wrapper()
    prompt = CLASSIFY_PROMPT.format(
        title=pain_point.title,
        body=pain_point.body,
        source=pain_point.source,
        region=pain_point.region,
    )
    result, meta = await wrapper.chat_completion(
        messages=[{"role": "user", "content": prompt}],
        response_model=ClassificationResult,
        temperature=0.1,
    )
    return result, meta
```

### Prompt Versioning
- All prompts stored as `.j2` files under `app/llm/prompts/` with version suffix: `classify.v1.j2`, `theme.v1.j2`, `pattern.v1.j2`, `prd.v1.j2`
- Never overwrite — create new version file for changes
- `LLMProcessingJob.prompt_version` records which version used (e.g., `classify.v1`)
- Loader validates name+version against whitelist in `app/config.py`
- No client-supplied prompt version

### Audit Logging (in Processing Worker)
```python
async def run_llm_stage(pain_point_id: int, stage: str, prompt_name: str, prompt_version: str, prompt: str, response_model: type[BaseModel]):
    job = LLMProcessingJob(
        pain_point_id=pain_point_id,
        stage=stage,
        status="running",
        provider="",
        model="",
        prompt_version=f"{prompt_name}.{prompt_version}",
        started_at=datetime.now(timezone.utc),
    )
    db.add(job)
    await db.commit()
    
    wrapper = get_llm_wrapper()
    try:
        result, meta = await wrapper.chat_completion(
            messages=[{"role": "user", "content": prompt}],
            response_model=response_model,
        )
        job.status = "completed"
        job.provider = meta.provider
        job.model = meta.model
        job.tokens_in = meta.tokens_in
        job.tokens_out = meta.tokens_out
        job.cost_usd = meta.cost_usd
        # Store raw sentiment for audit if present
        if hasattr(result, 'sentiment_score'):
            job.sentiment_raw = str(result.sentiment_score)
            job.sentiment_provider = meta.provider
    except Exception as e:
        job.status = "failed"
        job.error = str(e)
        # Do NOT swallow — re-raise after recording
        raise
    finally:
        job.finished_at = datetime.now(timezone.utc)
        await db.commit()
```

---

## Data Retention & Privacy Policy

### Data Categories & Retention

| Data Category | Sources | Retention | Legal Basis | PII Handling |
|---------------|---------|-----------|-------------|--------------|
| **CFPB Complaints** | CFPB API | 7 years (aligns with CFPB) | Public record (US government) | Names redacted by CFPB; store only `author` if present (rare) |
| **Hacker News Posts** | Algolia HN | Indefinite | Public forum (CC0-compatible) | Usernames public; store `author` as-is |
| **Play Store Reviews** | google-play-scraper | 3 years | Public reviews | Reviewer names public; store `author` as-is |
| **Business News RSS** | FT, WB, IMF | 2 years | Public articles | No PII in articles |
| **Humanitarian Sources** | Talk to Loop, etc. | Per source agreement | Consent/legitimate interest | **Pseudonymize at ingestion**: hash `author`, drop precise location, keep admin1/admin2 only |

### Privacy Controls
- **Right to deletion**: Admin endpoint `DELETE /api/v1/admin/pain-points/{id}` (audit logged)
- **Data minimization**: Only store fields needed for analysis; drop raw HTML, full article text after extraction
- **Encryption at rest**: SQLite file permissions 600; PostgreSQL with `pgcrypto` for sensitive columns
- **Access control**: Admin API key required for any write/delete; read endpoints public but rate-limited
- **Audit log**: All admin actions logged to `admin_audit_log` table (action, endpoint, ip, timestamp, payload_hash, success)

### Compliance Mapping
- **GDPR**: Lawful basis = legitimate interest (public data analysis); DPIA completed for humanitarian sources
- **CCPA**: No "sale" of data; opt-out not applicable (public sources); deletion honored
- **Sector-specific**: CFPB data governed by Dodd-Frank; financial complaint handling per Reg Z

---

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| **LLM Configuration** |
| `OPENAI_API_KEY` | Yes* | — | OpenAI API key (used by litellm OpenRouter provider). *Required if not using other provider keys. |
| `LLM_MODEL` | No | `gpt-4o-mini` | Default LLM model name for multi-provider LLM (e.g., `gpt-4o-mini`, `gemini-1.5-flash`, `llama-3.1-70b`). |
| `OPENROUTER_API_KEY` | No | — | OpenRouter API key (primary fallback provider for litellm). |
| `GEMINI_API_KEY` | No | — | Google Gemini API key (secondary fallback). |
| `GROQ_API_KEY` | No | — | Groq API key (tertiary fallback, fast inference). |
| `CEREBRAS_API_KEY` | No | — | Cerebras API key (fallback). |
| `MISTRAL_API_KEY` | No | — | Mistral API key (fallback). |
| `NVIDIA_NIM_API_KEY` | No | — | NVIDIA NIM API key (fallback). |
| **Admin Security** |
| `ADMIN_API_KEY` | Yes | — | Secret key for admin endpoints (`X-Admin-Key` header). Generate with `openssl rand -hex 32`. Must be ≥32 bytes. App hard-fails if missing/short. |
| **Reddit API (OAuth App-Only)** — **DISABLED** |
| `REDDIT_CLIENT_ID` | No | — | Reddit OAuth app client ID (from https://www.reddit.com/prefs/apps). |
| `REDDIT_CLIENT_SECRET` | No | — | Reddit OAuth app client secret. |
| `REDDIT_USER_AGENT` | No | `painpoint-aggregator/0.1` | User-Agent string for Reddit requests (include contact: `by u/yourusername`). |
| **Database** |
| `DATABASE_URL` | No | `sqlite+aiosqlite:///./data/app.db` | SQLAlchemy async connection string. Use `postgresql+asyncpg://user:pass@host/db` for production. |
| **Application** |
| `LOG_LEVEL` | No | `INFO` | Python logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`). |
| `ENVIRONMENT` | No | `development` | Runtime environment (`development`, `staging`, `production`). |
| **CFPB Connector (Phase 2)** |
| `CFPB_API_BASE` | No | `https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/` | CFPB REST API base URL. |
| `CFPB_PAGE_SIZE` | No | `1000` | Page size for CFPB pagination. |
| **Hacker News Algolia (Phase 4)** |
| `HN_ALGOLIA_API_BASE` | No | `https://hn.algolia.com/api/v1` | Algolia HN API base URL. |
| `HN_MAX_STORIES` | No | `1000` | Max stories to fetch per run. |
| **Google Play Store (Phase 5)** |
| `PLAYSTORE_APP_IDS` | No | — | Comma-separated list of package names to scrape (e.g., `com.example.app,com.another.app`). |
| `PLAYSTORE_MAX_REVIEWS` | No | `200` | Max reviews per app per run. |
| `PLAYSTORE_LANG` | No | `en` | Language code for reviews. |
| `PLAYSTORE_COUNTRY` | No | `us` | Country code for reviews. |
| **Elite RSS Connectors (Phase 6)** |
| `ELITE_RSS_FEEDS` | No | — | Comma-separated RSS feed URLs (e.g., `https://www.ft.com/rss,https://www.worldbank.org/en/news/rss`). |
| `ELITE_FETCH_INTERVAL_HOURS` | No | `6` | Polling interval for RSS feeds. |
| **Scheduler / Background Jobs** |
| `INGESTION_CRON_CFPB` | No | `0 2 * * *` | Cron expression for CFPB ingestion (daily 02:00 UTC). |
| `INGESTION_CRON_HN` | No | `0 */4 * * *` | Cron expression for HN ingestion (every 4 hours). |
| `INGESTION_CRON_PLAYSTORE` | No | `0 3 * * *` | Cron expression for Play Store ingestion (daily 03:00 UTC). |
| `INGESTION_CRON_ELITE` | No | `0 */6 * * *` | Cron expression for Elite RSS ingestion (every 6 hours). |
| `LLM_PROCESS_CRON` | No | `0 */2 * * *` | Cron expression for LLM batch processing (every 2 hours). |
| `PATTERN_DETECT_CRON` | No | `0 4 * * *` | Cron expression for cross-segment pattern detection (daily 04:00 UTC). |
| **Pattern Detection Config** |
| `DIVERGENCE_RATIO_THRESHOLD` | No | `5.0` | Threshold for significant cross-segment divergence (ratio > threshold or < 1/threshold). |

---

## Implementation & Testing Decisions

### Seam Architecture
- **Primary Testing Seam**: FastAPI HTTP API layer (`httpx.AsyncClient`) calling `/api/v1/...` endpoints against an async SQLite test database with mocked external HTTP APIs (CFPB/Algolia) and mocked litellm responses.
- **Secondary Seam**: Unit tests for individual connector parser functions, litellm fallback wrapper, and LLM task functions (classify, theme, prd).

### Testing Principles
- Test external behavior through endpoints and model contracts.
- Mock external networks (httpx responses) and LLM API calls to guarantee offline, fast test suites.
- Integration tests for full ingestion→LLM→PRD flow using test fixtures.

---

## Phase Milestones

1. **Phase 1: Foundation (Current)**: Async SQLAlchemy setup, DB migration schema, expanded `PainPoint` Pydantic model, `LLMProcessingJob` table, `CrossSegmentPattern` table, `HumanitarianDetail` table, `AdminAuditLog` table, admin auth middleware with hard-fail validation.
2. **Phase 2: First Connector (CFPB API)**: Ingestion script for CFPB API (Bottom segment, financial complaints).
3. **Phase 3: LLM Pipeline**: litellm integration with `LLMWrapper`, fallback handling, classification, theme extraction, audit logging, and persistence.
4. **Phase 4: Second Connector (HN Algolia)**: Ingestion for Hacker News Ask/Show HN posts (Middle segment, technology).
5. **Phase 5: Third Connector (Google Play Store)**: App reviews scraper for low-rating complaints (Middle segment, mobile apps).
6. **Phase 6: Elite Connector**: Business news RSS feedparser & article ingestion (Elite segment, economic/macro).
7. **Phase 7: Intelligence Layer**: Endpoint implementation for listing, filtering, cross-segment insights synthesis, pattern detection job, theme autocomplete.
8. **Phase 8: PRD Generator**: End-to-end endpoint `/api/v1/prd/generate` returning complete structured PRDs.
9. **Phase 9: RBAC & Advanced Admin** (Post-MVP): JWT authentication, roles (admin, analyst, viewer), audit log UI, advanced rate limiting.

---

## Risks & Mitigations

- **External API Rate Limits / Failure**: Implement exponential backoff retries and offline fixture fallback during testing.
- **LLM Provider Downtime / Latency**: Managed transparently by litellm fallback mechanisms across OpenRouter, Gemini, Groq, Cerebras, Mistral, NVIDIA NIM.
- **Data Volume Growth**: Asynchronous DB operations with indexed fields (`segment`, `domain`, `region`, `source`, `llm_status`, `dedup_hash`, `segments_present`) enabling smooth future migration to PostgreSQL.
- **PII Leakage**: Pseudonymization at ingestion for humanitarian sources; audit logging for all admin access; encryption at rest.
- **Admin Key Exposure**: Hard-fail startup validation; constant-time comparison; rate limiting; no wildcard CORS; audit logging.

---

## Success Metrics

- 100% test coverage across primary testing seams (FastAPI endpoints).
- Connector ingestion pipeline processing > 1,000 complaints per segment without schema errors.
- PRD synthesis execution returning valid structured JSON specifications in under 10 seconds.
- Multi-provider LLM failover completing within 2 seconds upon primary provider failure.
- Cross-segment pattern detection producing ≥5 validated insights per 30-day window.
- Admin endpoint authentication blocks 100% of requests without valid `X-Admin-Key`.

---

## Out of Scope

- Hardware, IoT, or Raspberry Pi integrations.
- Paid data acquisition subscriptions in initial phases.
- Frontend web applications (API and OpenAPI documentation only).
- Real-time streaming ingestion (batch-only for MVP).
- JWT/RBAC (Phase 9+).

---

## Further Notes

- The litellm library is the designated LLM abstraction layer. All provider-specific logic is encapsulated there.
- Canonical domain taxonomy is English enum (see `DOMAIN_TAXONOMY` in `app/config.py`). Indonesian aliases accepted at API boundary only via `DOMAIN_ALIASES_ID` mapping.
- Region codes follow ISO 3166-1 alpha-2; `GLOBAL` is a sentinel value for non-geographic sources (ADR 0001).
- `dedup_hash` enables cross-source deduplication (ADR 0002).
- Cross-segment divergence defined operationally via pairwise ratios (ADR 0003).
- Admin authentication hardened with mandatory ≥32 byte key, constant-time compare, rate limiting (ADR 0004).
- PRD generation uses structured prompt templates stored in `app/llm/prompts/` with version suffix (e.g., `prd.v1.j2`).
- Admin endpoints require `X-Admin-Key` header matching `ADMIN_API_KEY` env var.
- Reddit connector is disabled (RSS 404, JSON 403 since 2025) — code retained for reference only.
- Humanitarian sources use 1:1 `HumanitarianDetail` table with real columns for all queryable fields (admin1, admin2, sector, urgency, etc.).