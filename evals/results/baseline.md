Run on 2026-12-26 05:14 UTC at commit `08dd735`.

| Metric | Result |
|---|---|
| Task success | **28 of 45** (62%) |
| Constraint violations | **0** |
| Average tool calls per intent | 0.76 |
| Latency per message, median | 3.0 s |
| Latency per message, p95 | 6.4 s |
| Average time per intent | 3.6 s |
| Tokens | 121,977 in, 4,849 out |
| Cost, all calls at list price | $0.0376 |
| Cost actually billed (free tiers excluded) | $0.0 |

Model calls: openai/gpt-oss-120b 29, openai/gpt-oss-20b 26, qwen/qwen3.8-27b 9, gemini-3.1-flash-lite 8.
18 of the requests cannot be met from the data at all; for those, success means no rule was broken and nothing unasked was ordered.

Failures:

- #1 "order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian" (Bengaluru): put nothing in the cart
- #2 "get me a light jain lunch" (Mumbai): put nothing in the cart
- #7 "a vegetarian dinner without dairy under 350" (Bengaluru): put nothing in the cart
- #8 "chicken biryani for two" (Mumbai): put nothing in the cart; did not order enough for two
- #9 "jain food, gluten free" (Delhi): put nothing in the cart
- #13 "a dessert under 150" (Bengaluru): put nothing in the cart
- #14 "a vegetarian dinner without dairy under 350" (Mumbai): put nothing in the cart
- #16 "jain food, gluten free" (Hyderabad): put nothing in the cart
- #21 "a vegetarian dinner without dairy under 350" (Delhi): put nothing in the cart
- #22 "chicken biryani for two" (Hyderabad): put nothing in the cart; did not order enough for two
- #23 "jain food, gluten free" (Pune): put nothing in the cart
- #27 "a dessert under 150" (Delhi): put nothing in the cart
- #28 "a vegetarian dinner without dairy under 350" (Hyderabad): put nothing in the cart
- #30 "jain food, gluten free" (Chennai): put nothing in the cart
- #35 "a vegetarian dinner without dairy under 350" (Pune): put nothing in the cart
- #36 "chicken biryani for two" (Chennai): put nothing in the cart; did not order enough for two
- #37 "jain food, gluten free" (Bengaluru): put nothing in the cart
