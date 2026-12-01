# ADR 0002: Content-Based Deduplication Hash (`dedup_hash`)

## Status
Accepted

## Context
The same real-world complaint may appear in multiple sources (e.g., a Reddit post cross-posted to Hacker News, or a CFPB complaint also discussed on Reddit). The primary unique key `source + source_id` prevents duplicates within a source but not across sources.

## Decision
Add a nullable, indexed `dedup_hash` column to `PainPoint`. Computed as:
```
SHA-256(normalize(title + "\n" + body))
```
where `normalize` = lowercase → strip HTML → collapse whitespace → remove punctuation.

- Not a unique constraint (false positives possible)
- Used for soft-deduplication in analytics and PRD generation
- Computed at ingestion time, stored alongside the record
- Nullable because some sources may have empty title/body

## Consequences
- Cross-source duplicate detection via `GROUP BY dedup_hash HAVING COUNT(*) > 1`
- PRD generation can deduplicate input set by `dedup_hash`
- Index supports efficient lookups
- No schema migration needed for existing unique constraint on `source + source_id`