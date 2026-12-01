# ADR 0001: Reserved Region Code `GLOBAL`

## Status
Accepted

## Context
The GCIS ingests complaints from sources with clear geographic scope (CFPB → `US`, Play Store → per-country) and sources that are inherently global (Hacker News, global RSS feeds). We need a consistent way to represent "non-geographic" in the `region` field.

## Decision
Use the reserved string `GLOBAL` as a sentinel value in the `region` column. All non-geographic sources write `GLOBAL`. Geographic sources write ISO 3166-1 alpha-2 codes (`US`, `ID`, `CN`, `DE`, etc.).

## Consequences
- Simple equality filter: `WHERE region = 'GLOBAL'` or `WHERE region = 'US'`
- Single-column index on `region` serves all queries
- No nullable column or separate boolean flag needed
- `GLOBAL` is not a valid ISO 3166-1 code, so no collision risk
- API consumers can filter `region=GLOBAL` explicitly