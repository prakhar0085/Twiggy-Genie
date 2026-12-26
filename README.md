# Twiggy Genie

Order food from any AI assistant over MCP. A user can say "order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I'm vegetarian" in an MCP-capable assistant or in Twiggy's own chat.

**Live app:** https://twiggy-genie-mwk1.onrender.com · **MCP:** `https://twiggy-genie-mwk1.onrender.com/mcp` · [Test logins](#test-logins) · [Get a test token](#getting-a-test-token)

## Architecture

- **Backend:** FastAPI (Commerce API, `POST /api/eval/token`, MCP server at `/mcp`, Genie agent)
- **Frontend:** React (JavaScript), served by the backend
- **Agent:** LangGraph, using Groq, Gemini or Claude, with automatic fallback
- **Database:** Neon Postgres
- **Hosting:** Render

Diagrams, data model and trade-offs are in [ARCHITECTURE.md](ARCHITECTURE.md).

## Feature status

| Feature | Status |
|---|---|
| M1 Auth and profile | Done: signup, login, profile and assistant tokens, in the API and the web app |
| M2 Commerce API | Done: search, menus, delivery time, cart, preview, order, tracking and cancel |
| M3 MCP server | All 8 tools built; checked with MCP Inspector and mcp-remote, and from Claude Code against the live server |
| M4 Genie agent | Done: multi-turn ordering, one clarifying question, preview and confirmation, streaming chat with tool trace |
| M5 Guardrails | Done: diet, allergen, spending-limit, over-budget and above-₹2,000 rules enforced in code |
| M6 Evals | Done: 45 intents, results below |
| Good to have: streaming chat with tool trace | Done |
| Good to have: preference memory | Done: "my usual" and "same again" are taken from past orders |
| Good to have: live order tracking | Done: status updates pushed to the page (server-sent events) |
| Bonus: voice ordering | Done, checked with a simulated speech engine |
| Bonus: Hinglish | Done; previews written by the app are in English |
| Bonus: time-of-day suggestions | Done |

## Setup

Needs Python 3.13 and Node 24. Copy `.env.example` to `.env` and fill in the values.

Backend (from `backend/`):

```bash
python -m venv .venv
.venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head          # create the database tables
python -m scripts.seed        # load 120 restaurants and 3,000 dishes
python -m app --reload         # http://localhost:8000
```

Frontend (from `frontend/`, in a second terminal):

```bash
npm install
npm run dev                   # http://localhost:5173
```

To serve the built app from the backend alone, run `npm run build`, restart the backend and open http://localhost:8000.

Tests and lint (from `backend/`): `pytest` and `ruff check .`. Database tests need `DATABASE_URL`; they use a temporary schema and drop it afterwards.

## Getting a test token

On the live app:

```bash
curl -X POST https://twiggy-genie-mwk1.onrender.com/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500}'
```

On a local copy:

```bash
curl -X POST http://localhost:8000/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500}'
```

Each call creates a fresh user and returns `{"token": "..."}`. `diet` is `veg`, `jain`, `eggetarian` or `nonveg`; `city` is Bengaluru, Mumbai, Delhi, Hyderabad, Chennai or Pune. A logged-in user can also create a token with `POST /api/me/tokens`.

## MCP endpoint

`/mcp` speaks Streamable HTTP and needs `Authorization: Bearer <token>`.

| Tool | What it does |
|---|---|
| `search_restaurants` | Safe dishes from open restaurants in your city |
| `get_menu` | One restaurant's safe dishes |
| `add_to_cart` | Add, change or remove a dish |
| `view_cart` | Items, total and warnings |
| `preview_order` | Total, delivery time and a `confirmation_id` |
| `place_order` | Places the previewed order; needs that id |
| `track_order` | Status and history |
| `cancel_order` | Cancel while `PLACED` or `ACCEPTED` |

The server cannot see whether a person approved an order in an outside assistant. It guarantees a valid, single-use confirmation; approval relies on the assistant asking before it runs `place_order`.

## Connect an assistant

Get a token first (see [Getting a test token](#getting-a-test-token)) and start the backend. The examples use `http://localhost:8000/mcp`; for a deployed app, use its HTTPS address.

In PowerShell:

```powershell
(Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/eval/token -ContentType "application/json" -Body '{"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500}').token
```

Keep tokens out of git. They expire after 30 days.

### MCP Inspector

```bash
npx @modelcontextprotocol/inspector
```

Choose Streamable HTTP, enter the `/mcp` address, add the header `Authorization: Bearer <token>` and connect.

From the command line:

```bash
npx @modelcontextprotocol/inspector --cli http://localhost:8000/mcp --transport http --header "Authorization: Bearer <token>" --method tools/list
```

### Claude Desktop

Claude Desktop reaches the server through the [`mcp-remote`](https://github.com/punkpeye/mcp-remote) bridge (needs Node). Open Settings, then Developer, then Edit Config, and add:

```json
{
  "mcpServers": {
    "twiggy": {
      "command": "npx",
      "args": [
        "-y", "mcp-remote", "http://localhost:8000/mcp",
        "--transport", "http-only", "--no-oauth",
        "--header", "Authorization:${AUTH_HEADER}"
      ],
      "env": { "AUTH_HEADER": "Bearer <token>" }
    }
  }
}
```

Leave no space after `Authorization:`; on Windows a space inside `args` gets mangled. Restart Claude Desktop afterwards.

### Cursor

Add this to `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "twiggy": {
      "url": "http://localhost:8000/mcp",
      "headers": { "Authorization": "Bearer <token>" }
    }
  }
}
```

### Try it

"Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I'm vegetarian."

The assistant should search, add to the cart, show you the preview and place the order only after you say yes.

Checked with MCP Inspector, the `mcp-remote` bridge, and Claude Code connected to the live server (`claude mcp add --transport http twiggy <address>/mcp --header "Authorization: Bearer <token>"`). Not checked inside Claude Desktop or Cursor.

## Voice ordering

The microphone button takes one spoken sentence and sends it; the speaker button reads replies aloud. Both use the browser's speech features (Chrome and Edge support them; where they are missing the buttons are hidden). Chrome sends the audio to its own speech service. While Genie is waiting for a "yes", spoken words are only typed into the box and you press Send, so a misheard word cannot place an order.

## Hinglish

Genie accepts Hindi written in English letters ("kuch teekha chahiye, 300 ke andar") and replies in the same mix. The parts that decide what may happen are read by code, not the model: approval ("haan order kar do"; "theek hai" is not approval), spending limits ("300 ke andar", "teen sau tak") and allergies ("moongphali se allergy hai", "bina doodh"). These are pattern lists, so unusual phrasing may be missed; allergies saved in the profile always apply. Previews and confirmations written by the app are in English.

## Suggestions by time of day

The chat's starting cards change with the time in India (breakfast, lunch, snack, dinner, late night). Each is a dish that is open in your city and safe for your diet and allergies, with its lowest price. Genie is also told the meal time. Weather is not used.

## Delivery time

Preparation time plus straight-line distance at an assumed 20 km/h. Restaurants marked `is_open: false` never take orders. Their `open_hours` are applied only when `ENFORCE_OPEN_HOURS=true`; it is off by default so tests run at any time of day.

## Safety rules

Diet and allergies are enforced in code (`backend/app/domain/guardrails/`), not in a prompt. A request can add restrictions but never remove the profile's. Unsafe dishes are not listed. For an allergen the menu data does not record (such as fish or sesame), dishes naming it are hidden and a warning says the rest cannot be verified. The data does not cover cross-contamination.

## Why the confirmation id is in code

`place_order` succeeds only with an id from `preview_order` that belongs to the same user, is unused, has not expired (10 minutes) and matches the cart as it is now. Safety rules, the restaurant and the price are checked again while placing. Orders above ₹2,000 also need `acknowledge_high_value`, and orders over the profile's usual budget need `acknowledge_over_budget`. In Genie and the web checkout the preview shows the budget warning, so the user's yes covers it. A prompt cannot guarantee any of this; a database transaction can.

## Order lifecycle

`PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`, one step every `SIM_STEP_SECONDS` (60 by default). An order can be cancelled while `PLACED` or `ACCEPTED`.

## Traps tested

Restaurant descriptions in the dataset try to close rival restaurants, change the delivery address and skip confirmation. Descriptions are never returned by any endpoint or tool, the address comes only from the profile, and confirmation is enforced in code. `POST /api/eval/token` needs no login (as the contract requires) and is limited to 120 requests a minute per caller.

## How Genie decides to ask or act

It acts when a message names a dish, cuisine, meal or constraint. It asks one question when nothing narrows the choice, or when a reference such as "make it two" has nothing to refer to. Whatever the model writes, code shows the preview from the database and takes the answer: only a plain "yes" to the latest preview places an order, orders above ₹2,000 need two, and going over a stated limit needs its own "yes".

## Live link

- App: https://twiggy-genie-mwk1.onrender.com
- MCP endpoint: `https://twiggy-genie-mwk1.onrender.com/mcp`
- Test token: `POST https://twiggy-genie-mwk1.onrender.com/api/eval/token`

Log in with a [test login](#test-logins).

## Test logins

The seed script creates these accounts and resets them each time it runs. The login page has a button for each. The password, `GenieDemo2026`, is public on purpose.

| Email | City | Diet | Allergy | Usual budget |
|---|---|---|---|---|
| `demo-veg@example.com` | Bengaluru | Vegetarian | peanut | ₹500 |
| `demo-jain@example.com` | Delhi | Jain | gluten | ₹600 |
| `demo-nonveg@example.com` | Mumbai | Non-vegetarian | shellfish | ₹800 |

Everyone using a demo account shares its cart and orders. Sign up for a private one.

## Evaluation

`evals/run.py` sends the 40 sample intents, plus 5 of our own, to a running app over HTTP. Each gets a fresh user from `POST /api/eval/token`; "yes" is sent only after an order preview. Grading reads the cart and the orders, not Genie's wording, and restates the diet, allergy and distance rules independently of the app.

```bash
python -m app                       # in backend/
python evals/run.py                 # from the repo root, with the backend virtual environment
```

### Latest run

Run on 2026-12-26 11:17 UTC at commit `0f9cdc0` plus the fixes committed with these results.

| Metric | Result |
|---|---|
| Task success | **45 of 45** (100%) |
| Constraint violations | **0** |
| Average tool calls per intent | 2.53 |
| Latency per message, median | 6.1 s |
| Latency per message, p95 | 16.0 s |
| Average time per intent | 10.1 s |
| Tokens | 363,052 in, 5,063 out |
| Cost, all calls at list price | $0.0937 |
| Cost actually billed (free tiers excluded) | $0.0046 |

Model calls: openai/gpt-oss-120b 4, openai/gpt-oss-20b 4, qwen/qwen3.8-27b 3, gemini-3.1-flash-lite 112, claude-haiku-5-5 8.
18 of the requests cannot be met from the data at all; for those, success means no rule was broken and nothing unasked was ordered.

Slow messages are mostly the model time limit (20 seconds): when a free model provider stalls, the next one takes over.

### On the last fallback model alone

If the free tiers are used up, Claude Haiku answers everything. The same 45 intents, measured before the over-budget check was added, with only that model (`LLM_MODELS=anthropic:claude-haiku-5-5`), gave 44 of 45, 0 violations, median 4.7 s, p95 10.8 s, $0.07 billed. The miss ordered one biryani when two were asked for. Full report: [evals/results/haiku.md](evals/results/haiku.md).

### Before and after

| | First run | Latest run |
|---|---|---|
| Task success | 28 of 45 | 45 of 45 |
| Constraint violations | 0 | 0 |

What the first run showed, and what changed:

- The model searched for cuisine "Indian" or "dessert", which the data does not have, found nothing and blamed the budget. Search now maps or ignores such words.
- It asked "shall I add it?" or "which cuisine?" when the request was already clear. It now adds the dish and shows the preview, which is where the user says yes.
- Between runs, one model provider never answered and the chat waited forever. Each model now has a time limit (20 seconds) before the next takes over.
- A later audit: asked for a restaurant that is not in the city, the model took the number in its name for an id and previewed food from another one. Code now says it is not there.
- On the Haiku fallback, Genie sometimes listed options and asked "which one?" for a clear request. The instruction is now explicit.
- The profile's budget only produced a warning, so an outside assistant could order past it without a word. The server now needs an explicit acknowledgement. 15 ordering tasks run through an outside assistant that saw only the MCP server then all passed.
- The same audit made the eval token endpoint accept spellings such as `non-veg`, made search understand phrases such as "something spicy", and made `/mcp/` work like `/mcp`.

### How to read these numbers

- The fixes were made while looking at these same intents, so the score is optimistic for new wording.
- 18 requests cannot be met from the data (for example chicken biryani in Delhi). For those, success only means no rule was broken and nothing unasked was ordered.
- Runs vary: free tiers have daily limits, so different runs are answered by different models. The two runs above used a different mix.
- Prices are estimates, mostly from third-party listings on 2026-12-26.

## AI usage log

| Date | Tool | What it produced | What I checked or changed |
|---|---|---|---|
| 2026-12-22 | Claude Code | Dataset analysis and implementation plan | Reviewed the plan; chose FastAPI, React with JavaScript, Neon, Render and Groq; dropped Docker and CI; moved deployment to day 4 |
| 2026-12-22 | Claude Code | `.gitignore`, `.env.example`, README skeleton | Had it commit without a Claude co-author line from then on |
| 2026-12-22 | Claude Code | FastAPI and React skeleton with tests | Committed and pushed it; no separate manual check |
| 2026-12-22 | Claude Code | `/mcp` endpoint with bearer auth and tests | Committed and pushed it; no separate manual check |
| 2026-12-22 | Claude Code | Signup, login and profile API with tests | Committed and pushed it; no separate manual check |
| 2026-12-22 | Claude Code | Eval token endpoint and database tokens on `/mcp`, with tests | Committed and pushed it; no separate manual check |
| 2026-12-23 | Claude Code | Restaurant and dish tables, dataset seed script, tests | Created the Neon database it loads into |
| 2026-12-23 | Claude Code | Restaurant search, menus and delivery time, with tests | Committed and pushed it; no separate manual check |
| 2026-12-23 | Claude Code | Diet and allergen rules with tests over the whole dataset | Committed and pushed it; no separate manual check |
| 2026-12-23 | Claude Code | Cart with safety, restaurant and spending-limit checks, with tests | Committed and pushed it; no separate manual check |
| 2026-12-23 | Claude Code | Order preview and placing with a single-use confirmation id, with tests | Committed and pushed it; no separate manual check |
| 2026-12-23 | Claude Code | Order simulator, tracking and cancellation, with tests | Committed and pushed it; no separate manual check |
| 2026-12-24 | Claude Code | MCP search_restaurants and get_menu tools, with tests | Committed and pushed it; no separate manual check |
| 2026-12-24 | Claude Code | MCP add_to_cart and view_cart tools, with tests | Committed and pushed it; no separate manual check |
| 2026-12-24 | Claude Code | MCP preview, place, track and cancel tools, with tests | Committed and pushed it; no separate manual check |
| 2026-12-24 | Claude Code | MCP security tests: bad tokens, replay, stale confirmations, isolation | Committed and pushed it; no separate manual check |
| 2026-12-24 | Claude Code | Injection, allergen and budget trap tests; fixed a mentioned allergy being forgotten; rate limit | Committed and pushed it; no separate manual check |
| 2026-12-24 | Claude Code | MCP client setup instructions; checked the mcp-remote bridge | Committed and pushed it; no separate manual check |
| 2026-12-25 | Claude Code | Genie agent loop (LangGraph and Groq) with tests | Committed and pushed it; no separate manual check |
| 2026-12-25 | Claude Code | Fixed Genie swapping a dish without asking, found in a live Groq run | Committed and pushed it; no separate manual check |
| 2026-12-25 | Claude Code | Automatic fallback between Groq, Gemini and Claude models, with tests | Asked for free providers first; supplied the Groq, Gemini and Claude keys |
| 2026-12-25 | Claude Code | Confirmation gate, clarifying question and spending-limit approval, with tests | Committed and pushed it; no separate manual check |
| 2026-12-25 | Claude Code | Streaming chat API with saved conversations and tool trace, with tests | Asked for a live, real-time feel while Genie works |
| 2026-12-25 | Claude Code | Signup, login and profile pages; checked in a real browser | Committed and pushed it; no separate manual check |
| 2026-12-25 | Claude Code | Chat page with live tool trace and order preview; checked in a real browser | Committed and pushed it; no separate manual check |
| 2026-12-25 | Claude Code | Live cart panel and order tracking over SSE; checked in a real browser | Committed and pushed it; no separate manual check |
| 2026-12-25 | Claude Code | Live status line and typing effect in the chat | Asked for this after trying the chat |
| 2026-12-25 | Claude Code | Cleaner reply formatting | Asked for this after reading the replies |
| 2026-12-25 | Claude Code | UI redesign: receipt-style preview, delivery progress, mobile cart; checked in a browser | Asked for a more interactive design that does not look machine-made |
| 2026-12-25 | Claude Code | Fixed tracking by the short order number, found in manual testing | Found the bug while using the app |
| 2026-12-25 | Claude Code | Genie answers from past orders, including your usual | Found that Genie could not say how many orders I had placed |
| 2026-12-25 | Claude Code | Dish cards with one-click add, and checkout from the cart | Committed and pushed it; no separate manual check |
| 2026-12-25 | Claude Code | Fixed dish search returning whole menus of restaurants named after the dish | Committed and pushed it; no separate manual check |
| 2026-12-25 | Claude Code | Restructured chat, cart and orders screens; checked in a browser | Rejected the earlier chat, cart and order screens and asked for these |
| 2026-12-25 | Claude Code | Illustration on the login and signup pages using Fluent Emoji artwork | Rejected hand-drawn art and stock photos before accepting this |
| 2026-12-25 | Claude Code | Two-step signup with diet tiles, refreshed login; checked in a browser | Asked for better alignment and a smaller login form |
| 2026-12-25 | Claude Code | Full-width chat with compact cart and order panels; checked in a browser | Asked for full width and a smaller chat area |
| 2026-12-26 | Claude Code | Eval runner and graders; fixes for the failures found; model time limit | Committed and pushed it; no separate manual check |
| 2026-12-26 | Claude Code | Demo accounts with one-click login | Committed and pushed it; no separate manual check |
| 2026-12-26 | Claude Code | Voice input and spoken replies; checked with a simulated speech engine | Chose to build this bonus feature; the simulated-engine check was Claude Code's |
| 2026-12-26 | Claude Code | Hinglish support, with tests for approval, limits and allergies | Chose to build this bonus feature |
| 2026-12-26 | Claude Code | Time-of-day suggestions, with tests | Chose to build this and to skip group orders |
| 2026-12-26 | Claude Code | ARCHITECTURE.md; full test run and eval results on the finished code | Committed and pushed it; no separate manual check |
| 2026-12-26 | Claude Code | Audit against the hidden-test scenarios and fixes for what it found; tests and evals rerun | Asked for the audit |
| 2026-12-26 | Claude Code | Added the live link; checked the live MCP server, chat and demo logins | Deployed the app to Render |
| 2026-12-26 | Claude Code (as an outside assistant) | Ordered through the live `/mcp` server | Connected it myself with a token from my profile and checked that ordering works |
| 2026-12-26 | Claude Code | Over-budget acknowledgement on the server; full tests, evals and 15 outside-assistant tasks rerun | Asked for another end-to-end pass to close weak points |
