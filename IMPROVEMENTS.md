# Improvement Proposals — LLM Council

This document captures how the system works today and prioritized improvements.
Items marked **Done in this PR** are implemented; others are proposals for follow-up.

## How it works

```
User question (single turn per conversation)
  → Stage 1: Parallel OpenRouter queries to COUNCIL_MODELS
  → Stage 2: Anonymized peer review ("Response A/B/C…") + ranking parse
  → Aggregate rankings (average position across peers)
  → Stage 3: CHAIRMAN_MODEL synthesizes a final answer
  → UI streams each stage via SSE; JSON files store conversations
```

Key design choice: Stage 2 anonymization prevents models from favoring known brands.
De-anonymization is for display only (bold model names in the UI).

## Done in this PR

1. **Persist Stage 2 metadata** — `label_to_model` and `aggregate_rankings` are saved with assistant messages so reloaded conversations still de-anonymize correctly.
2. **SSE buffer safety** — Frontend accumulates partial chunks before JSON.parse.
3. **Shared httpx client** — Reuses connections; closes on app shutdown.
4. **Delete conversations** — `DELETE /api/conversations/{id}` + sidebar UI.
5. **Config endpoint** — `GET /api/config` exposes council/chairman and API-key status (no secrets).
6. **Ranking parser hardening** — Case-insensitive `FINAL RANKING`, dedupe, prefer `parsed_ranking` for aggregates.
7. **Stream failure path** — Empty Stage 1 yields a clear SSE error instead of crashing later stages.
8. **UX clarity** — Empty-state CTA, single-turn completion notice, error banner, API status in sidebar.
9. **Unit tests** — `backend/test_council.py` for parse/aggregate (no API key needed).
10. **`.env.example`** — Documents required `OPENROUTER_API_KEY`.

## High priority proposals

### P0 — Reliability & correctness

| Proposal | Why |
|----------|-----|
| Shuffle Stage 1 order before labeling | Prevents position bias (Response A always first in the prompt). |
| Exclude self-response from peer review | Models still judge their own anonymized answer; optional skip reduces self-bias. |
| Persist request/response timings & model errors | Debugging flaky OpenRouter failures is currently stdout-only. |
| Structured Stage 2 output (`response_format` / JSON schema) | Regex ranking parse remains brittle across models. |

### P1 — Product features

| Proposal | Why |
|----------|-----|
| Configurable council/chairman in UI | Editing `config.py` is awkward; expose editable list via settings panel. |
| Export conversation (Markdown / JSON) | Useful for book-club / research workflows that motivated the project. |
| Token / cost estimate display | OpenRouter usage can get expensive with 4× Stage1 + 4× Stage2 + chairman. |
| Multi-turn mode (optional) | Today is intentionally single-turn; follow-ups would need history in prompts. |
| Streaming token display within a stage | Stage completion events exist; token streaming would feel faster. |

### P2 — Architecture & ops

| Proposal | Why |
|----------|-----|
| SQLite instead of JSON files | Concurrent writes / indexing / migrations become easier. |
| Rate limiting & request cancellation | Long council runs need AbortController + backend cancel. |
| Docker Compose one-command start | Lowers setup friction beyond `./start.sh`. |
| CI (lint + `unittest`) | Catch ranking parse regressions on PRs. |
| Model allowlist validation against OpenRouter | Fail fast on typos / retired model IDs. |

## Suggested next slice

1. Shuffle anonymized labels each run.
2. Settings UI to pick council + chairman (backed by `/api/config` PATCH).
3. Markdown export of Stage 1–3 + aggregate rankings.
4. GitHub Actions: `uv run python -m unittest backend.test_council`.
