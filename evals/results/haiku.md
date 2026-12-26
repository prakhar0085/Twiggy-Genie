Run on 2026-12-26 08:39 UTC at commit `ccef5ac plus uncommitted changes`.

| Metric | Result |
|---|---|
| Task success | **44 of 45** (98%) |
| Constraint violations | **0** |
| Average tool calls per intent | 3.09 |
| Latency per message, median | 4.7 s |
| Latency per message, p95 | 10.8 s |
| Average time per intent | 8.3 s |
| Tokens | 606,560 in, 18,740 out |
| Cost, all calls at list price | $0.07 |
| Cost actually billed (free tiers excluded) | $0.07 |

Model calls: claude-haiku-5-5 130.
18 of the requests cannot be met from the data at all; for those, success means no rule was broken and nothing unasked was ordered.

Failures:

- #8 "chicken biryani for two" (Mumbai): did not order enough for two
