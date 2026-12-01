# Test Coverage Audit — post Alembic

## Ticket 01: Foundation — 6/6 AC ✅
- AC#1: 5 tables via alembic upgrade head
- AC#2–6: covered by test_foundation.py (7 tests) + test_security.py (5 tests)

## Ticket 03a: LLMWrapper — 6/6 AC ✅
- test_llm_wrapper.py: 6 tests, one per AC

## Ticket 03b: Classification+Theme — 3/6 AC ⚠️ RETROFIT NEEDED
- Missing: AC#1 (admin endpoint), AC#5 (stage coverage), AC#6 (worker idempotency)
- Weak: AC#2/3/4 are function-level, not DB integration

## Ticket 07: Intelligence — UNKNOWN, likely under-tested (3 tests for 6 AC)
## Ticket 08: PRD Generator — 1/6 AC ⚠️ DEFERRED
- test_prd.py only verifies route returns 422 (route exists)
