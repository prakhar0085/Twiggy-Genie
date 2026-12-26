# Architecture

Twiggy Genie is food ordering that an AI assistant can drive safely. The rule behind the design: **the model proposes, code decides.** A model understands the request and picks tools. Everything that matters for safety or money is checked by code that no prompt can change.

## Overview

One FastAPI process serves the REST API, the MCP server, the Genie agent and the built React app.

```mermaid
flowchart LR
  U[User] --> W["React web app"]
  X["Claude Desktop / Cursor / Inspector"]
  subgraph S["FastAPI process"]
    R["REST API /api"]
    G["Genie agent (LangGraph)"]
    M["MCP server /mcp"]
    D["Domain rules: catalog, cart, checkout, orders, guardrails"]
    O["Order simulator"]
  end
  W -->|"cookie, server-sent events"| R
  R --> G
  G -->|"MCP over loopback, user's token"| M
  G --> L["LLM providers"]
  X -->|"bearer token"| M
  R --> D
  M --> D
  O --> D
  D --> DB[("Postgres (Neon)")]
```

REST routes and MCP tools are thin adapters over the same domain functions, so there is no path that skips a rule. Genie is an ordinary MCP client of its own server: it has no private way to touch a cart or place an order.

## Components

| Path | Responsibility |
|---|---|
| `backend/app/domain/` | Business rules. Imports no web or LLM code |
| `backend/app/api/` | REST routes: auth, profile, catalog, cart, orders, chat, eval token |
| `backend/app/mcp_server/` | The 8 tools, bearer authentication, typed schemas |
| `backend/app/genie/` | Agent loop, confirmation gate, what code reads from the user's words, model fallback |
| `backend/app/jobs/` | Order status simulator |
| `frontend/src/` | React in JavaScript: chat, cart, orders, profile, voice |
| `evals/` | End-to-end runner and independent graders |

## Data model

```mermaid
erDiagram
  users ||--|| profiles : has
  users ||--o{ tokens : owns
  users ||--o| carts : owns
  users ||--o{ confirmations : previews
  users ||--o{ orders : places
  users ||--o{ conversations : has
  restaurants ||--o{ dishes : serves
  restaurants ||--o{ orders : receives
  carts ||--o{ cart_items : contains
  dishes ||--o{ cart_items : "added as"
  confirmations ||--o| orders : becomes
  orders ||--o{ order_items : contains
  orders ||--o{ order_events : logs
```

| Table | Notes |
|---|---|
| `users`, `profiles` | Argon2 password hash; diet, allergens, city, coordinates, usual budget |
| `tokens` | Only the SHA-256 hash is stored. Kinds: web session, MCP, eval, Genie |
| `restaurants`, `dishes` | The dataset, keeping its ids. `description` is stored and never returned |
| `carts`, `cart_items` | One cart per user, one restaurant at a time. `version` rises on every change; `constraints` holds limits and allergies the user stated |
| `confirmations` | What a preview showed: cart version, snapshot, expiry, time consumed |
| `orders`, `order_items`, `order_events` | Names and prices are copied, so history does not change with the menu. `confirmation_id` is unique |
| `conversations` | Genie's history and pending question, as JSON |

Money is whole rupees. Schema changes are Alembic migrations in `backend/migrations/`.

## Authentication and isolation

- The web app uses an `httpOnly`, `SameSite=Lax` session cookie. Assistants use a bearer token.
- `POST /api/eval/token` creates a fresh user and returns its token, as the contract requires. It needs no login, so it is rate limited.
- A web session cookie is not accepted on `/mcp`. A bearer token cannot mint further tokens.
- The user id comes only from the token. **No tool or endpoint takes it as input.** Every query is filtered by it, and another user's order looks the same as one that does not exist.

## MCP server

Streamable HTTP, stateless, using the official Python SDK 2.x. It serves current and 2025-era clients. A host allowlist guards against DNS rebinding. The SDK's OAuth metadata is deliberately not advertised, because tokens are issued by this app.

| Tool | Input | Returns |
|---|---|---|
| `search_restaurants` | query, cuisine, veg_only, price, spice, rating, delivery time, extra allergies | Safe dishes from open restaurants |
| `get_menu` | restaurant_id | That restaurant's safe dishes |
| `add_to_cart` | dish_id, quantity, `add` or `set`, replace_cart, extra allergies, max_total | The cart |
| `view_cart` | none | Items, total, warnings |
| `preview_order` | max_total | `confirmation_id`, total, delivery time, address |
| `place_order` | confirmation_id, acknowledge_high_value, acknowledge_over_budget | The order |
| `track_order` | order_id (optional) | Status and history |
| `cancel_order` | order_id | Status |

Outputs have typed schemas. Refusals are tool errors of the form `CODE: sentence`, so an assistant can correct itself.

## Order confirmation

A prompt is a request; a database check is a guarantee. `place_order` works only with an id from `preview_order`.

```mermaid
sequenceDiagram
  participant A as Assistant or Genie
  participant S as Server
  participant DB as Postgres
  A->>S: preview_order
  S->>DB: check rules, store confirmation (10 minutes)
  S-->>A: confirmation_id, total, delivery time
  A->>S: place_order(confirmation_id)
  S->>DB: lock cart, read confirmation
  Note over S,DB: same user, unused, unexpired, same cart version, same price and address
  S->>DB: check diet, allergies, restaurant and limits again
  S->>DB: consume id and create order, in one transaction
  S-->>A: order, or a reason it was refused
```

The cart lock makes simultaneous calls run one after another; a test sends several at once and gets exactly one order. Orders above ₹2,000 also need `acknowledge_high_value`, and orders over the usual budget need `acknowledge_over_budget`.

**Limit of this design:** an outside assistant controls its own conversation, so the server cannot prove that a person said yes. It guarantees a valid, fresh, single-use id; approval relies on the assistant asking before it runs `place_order`. In Genie, code enforces it.

## Guardrails

| Rule | Where |
|---|---|
| Diet and allergies | `domain/guardrails/rules.py`, applied at search, add, preview and place |
| Unknown allergens (fish, sesame) | Dishes naming them are hidden and a warning says the rest cannot be verified |
| Requests only tighten | Tool arguments add allergies and limits; they cannot remove the profile's |
| Closed restaurants and other cities | Refused at add, preview and place |
| Spending limit stated by the user | Stored on the cart; only the user's own words can raise it |
| Above ₹2,000 | A second yes |
| Over the profile's usual budget | Refused until acknowledged; the preview shows the warning first |
| Injected restaurant text | Descriptions are never returned by any endpoint or tool, so no model sees them. No tool can change the address |

## Genie

```mermaid
flowchart TD
  M["User message"] --> Y{"A plain yes to a pending preview?"}
  Y -->|yes| P["Code calls place_order (twice asked above 2000)"]
  Y -->|no| V{"Too vague, or refers to nothing?"}
  V -->|yes| Q["Code asks one question"]
  V -->|no| A["Model picks tools over MCP, at most 8 rounds"]
  A --> R{"Refused: over limit or other restaurant?"}
  R -->|yes| AU["Code asks the user"]
  R -->|no| C{"Cart changed?"}
  C -->|yes| PR["Code shows the preview from the database"]
  C -->|no| T["Model's answer"]
```

- The model is **never given `place_order`**.
- Code reads approval, spending limits and allergies from the user's words, in English and Hinglish. A pending preview lasts for one message.
- The preview the user approves is written from the database, not by the model.
- **Deciding to ask or act:** act when a message names a dish, cuisine, meal, diet, price or taste. Ask only when nothing narrows the choice, or a reference such as "make it two" has nothing to refer to.
- Models are tried in order: three Groq models, Gemini, then Claude. A rate limit, error, empty reply or 20 seconds of silence moves to the next.

## Order lifecycle

```mermaid
stateDiagram-v2
  [*] --> PLACED
  PLACED --> ACCEPTED
  ACCEPTED --> PREPARING
  PREPARING --> OUT_FOR_DELIVERY
  OUT_FOR_DELIVERY --> DELIVERED
  PLACED --> CANCELLED
  ACCEPTED --> CANCELLED
```

Each order stores when its next step is due. A background task advances due orders and every read catches up, so a restart loses nothing. The task stops querying when nothing is in progress, so an idle app does not keep the serverless database awake. Changes are pushed to the browser as server-sent events.

## Trade-offs

| Decision | Why | Cost |
|---|---|---|
| One process for everything | One deployment, no CORS, one URL for tests | Rate limits, the simulator and the busy-chat guard are in memory, so it runs as a single instance |
| Opaque tokens in Postgres | Revocable and simple | A database read per request; no OAuth for third-party sign-in |
| Stateless MCP | No session store; restarts are harmless | No server-initiated messages to clients |
| No Redis | Postgres transactions already make confirmations safe | Limits reset on restart |
| Conversation saved as JSON, not a LangGraph checkpointer | The gate's state is small and explicit | History is trimmed by hand |
| Code reads yes, limits and allergies | Cannot be talked round | Pattern lists miss unusual phrasing |
| Free model tiers with fallback | No cost | Behaviour and speed vary between models |
| Opening hours off by default | Tests work at any hour | `is_open` is the only closure rule unless `ENFORCE_OPEN_HOURS=true` |

## Assumptions and limitations

- Delivery time is preparation time plus straight-line distance at 20 km/h.
- The data has no delivery fees or taxes, so totals are item prices.
- Allergy checks rely on the dataset's labels and do not cover cross-contamination.
- A user with no coordinates is placed at the centre of their city's restaurants.
- Group ordering is not built.

## What testing changed

- The model searched for cuisines that do not exist ("Indian", "dessert"), found nothing and blamed the budget. Search now maps or ignores them.
- A model provider once never answered and the chat waited indefinitely. Each model now has a time limit.
- A live run showed Genie swapping a dish to get round a spending limit. Such refusals now end the turn and code asks the user.
- An allergy mentioned in chat was forgotten when the cart was emptied. It now stays until an order is placed or the cart is cleared.
- Asked for a restaurant that is not in the city, the model guessed an id from the number in its name and previewed another one. Code now answers before the model does.
- Outside assistants asked "which one?" where Genie would have acted. The MCP server instructions now say to add the best match and preview it.

Evaluation method and results are in the [README](README.md#evaluation).
