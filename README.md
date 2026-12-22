# Twiggy Genie

Order food from any AI assistant over MCP. A user can say "order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I'm vegetarian" in an MCP-capable assistant or in Twiggy's own chat.

## Planned architecture

- **Backend:** FastAPI (Commerce API, `POST /api/eval/token`, MCP server at `/mcp`, Genie agent)
- **Frontend:** React (JavaScript), served by the backend
- **Agent:** LangGraph with Groq
- **Database:** Neon Postgres
- **Hosting:** Render

## Feature status

| Feature | Status |
|---|---|
| M1 Auth and profile | Not started |
| M2 Commerce API | Not started |
| M3 MCP server | Not started |
| M4 Genie agent | Not started |
| M5 Guardrails | Not started |
| M6 Evals | Not started |

## Setup

Copy `.env.example` to `.env` and fill in the values. Run instructions will be added with the application code.

## Live link

Not deployed yet.

## Test logins

Not available yet.

## AI usage log

| Date | Tool | What it produced | What I checked or changed |
|---|---|---|---|
| 2026-12-22 | Claude Code | Dataset analysis and implementation plan | Reviewed the plan; chose FastAPI, React with JavaScript, Neon, Render and Groq; dropped Docker and CI; moved deployment to day 4 |
| 2026-12-22 | Claude Code | `.gitignore`, `.env.example`, README skeleton | |
