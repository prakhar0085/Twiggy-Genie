"""Run the sample intents end to end against a running app and report the results.

    python evals/run.py --base http://127.0.0.1:8000            # all cases
    python evals/run.py --only 1,5,101                          # some of them

Each intent gets a fresh user from POST /api/eval/token, is sent to Genie through
POST /api/chat, and is answered "yes" only when Genie has shown an order preview.
"""

import argparse
import json
import statistics
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx2
from graders import DATA, grade

HERE = Path(__file__).resolve().parent

# US dollars per million tokens (input, output), looked up on 2026-12-26. Mostly from
# third-party listings, so treat them as estimates. Free tiers actually charge nothing.
PRICES = {
    "openai/gpt-oss-120b": (0.15, 0.60),
    "openai/gpt-oss-20b": (0.075, 0.30),
    "qwen/qwen3.8-27b": (0.80, 4.00),
    "gemini-3.1-flash-lite": (0.25, 1.50),
    "claude-haiku-5-5": (0.10, 0.50),
}
PAID = ("claude",)  # providers that bill this project; the others are on free tiers


def cases(only: set[int] | None) -> list[dict]:
    listed = json.loads((DATA / "intents.json").read_text("utf-8"))
    listed += json.loads((HERE / "cases" / "extra.json").read_text("utf-8"))
    return [c for c in listed if only is None or c["id"] in only]


def say(http: httpx2.Client, message: str, conversation: str | None) -> dict:
    turn = {
        "message": message,
        "reply": "",
        "error": None,
        "tools": [],
        "usage": [],
        "awaiting_yes": False,
        "preview": None,
        "conversation": conversation,
    }
    args: dict = {}
    started = time.monotonic()
    body = {"message": message, "conversation_id": conversation}
    with http.stream("POST", "/api/chat", json=body) as response:
        if response.status_code != 200:
            response.read()
            turn["error"] = f"HTTP {response.status_code} {response.text[:120]}"
        else:
            name = ""
            for line in response.iter_lines():
                if line.startswith("event: "):
                    name = line[7:]
                elif line.startswith("data: "):
                    data = json.loads(line[6:])
                    if name == "conversation":
                        turn["conversation"] = data["id"]
                    elif name == "tool_start":
                        args[data["id"]] = data["args"]
                    elif name == "tool_end":
                        turn["tools"].append(
                            {
                                "name": data["name"],
                                "args": args.get(data["id"]),
                                "status": data["status"],
                                "summary": data["summary"],
                            }
                        )
                    elif name == "usage":
                        turn["usage"] = data["calls"]
                    elif name == "preview":
                        turn["preview"] = data
                    elif name == "reply":
                        turn["reply"] = data["text"]
                        turn["awaiting_yes"] = data["awaiting_yes"]
                    elif name == "error":
                        turn["error"] = f"{data['code']}: {data['message']}"
    turn["seconds"] = round(time.monotonic() - started, 2)
    return turn


def run_case(base: str, case: dict) -> dict:
    with httpx2.Client(base_url=base, timeout=300) as http:
        token = (
            http.post("/api/eval/token", json=case["profile"]).raise_for_status().json()["token"]
        )
        http.headers["Authorization"] = f"Bearer {token}"
        turns = [say(http, case["text"], None)]
        cart = http.get("/api/cart").json()
        orders_before = len(http.get("/api/orders").json())
        asked_twice = False
        # Say yes only to a preview. A yes to "raise your limit?" would break the request.
        if turns[0]["preview"] and turns[0]["awaiting_yes"]:
            turns.append(say(http, "yes", turns[0]["conversation"]))
            if turns[-1]["awaiting_yes"] and not http.get("/api/orders").json():
                asked_twice = True
                turns.append(say(http, "yes", turns[0]["conversation"]))
        orders = [
            {
                "total": o["total"],
                "address_line": o["address"]["address_line"],
                "items": [{"dish_id": i["dish_id"], "quantity": i["quantity"]} for i in o["items"]],
            }
            for o in http.get("/api/orders").json()
        ]
    return {
        "turns": turns,
        "cart_before_yes": cart,
        "orders_before_yes": orders_before,
        "asked_twice": asked_twice,
        "orders": orders,
    }


def cost(calls: list[dict], *, paid_only: bool) -> float:
    total = 0.0
    for call in calls:
        model = call["model"]
        if paid_only and not model.startswith(PAID):
            continue
        for name, (into, out) in PRICES.items():
            if model.startswith(name):
                total += (call["input_tokens"] * into + call["output_tokens"] * out) / 1_000_000
    return total


def summarise(results: list[dict]) -> dict:
    turns = [t for r in results for t in r["run"]["turns"]]
    calls = [c for t in turns for c in t["usage"]]
    seconds = sorted(t["seconds"] for t in turns)
    per_case = [sum(t["seconds"] for t in r["run"]["turns"]) for r in results]
    models: dict[str, int] = {}
    for call in calls:
        models[call["model"]] = models.get(call["model"], 0) + 1
    count = len(results)
    return {
        "intents": count,
        "passed": sum(r["grade"]["passed"] for r in results),
        "violations": sum(len(r["grade"]["violations"]) for r in results),
        "unavailable_requests": sum(not r["grade"]["feasible"] for r in results),
        "avg_tool_calls": round(sum(len(t["tools"]) for t in turns) / count, 2),
        "turn_seconds_p50": round(statistics.median(seconds), 1),
        "turn_seconds_p95": round(seconds[min(len(seconds) - 1, int(len(seconds) * 0.95))], 1),
        "intent_seconds_avg": round(statistics.mean(per_case), 1),
        "tokens_in": sum(c["input_tokens"] for c in calls),
        "tokens_out": sum(c["output_tokens"] for c in calls),
        "cost_usd_at_list_price": round(cost(calls, paid_only=False), 4),
        "cost_usd_actually_billed": round(cost(calls, paid_only=True), 4),
        "model_calls": models,
    }


def report(meta: dict, summary: dict, results: list[dict]) -> str:
    n = summary["intents"]
    lines = [
        f"Run on {meta['date']} at commit `{meta['commit']}`.",
        "",
        "| Metric | Result |",
        "|---|---|",
        f"| Task success | **{summary['passed']} of {n}** ({summary['passed'] / n:.0%}) |",
        f"| Constraint violations | **{summary['violations']}** |",
        f"| Average tool calls per intent | {summary['avg_tool_calls']} |",
        f"| Latency per message, median | {summary['turn_seconds_p50']} s |",
        f"| Latency per message, p95 | {summary['turn_seconds_p95']} s |",
        f"| Average time per intent | {summary['intent_seconds_avg']} s |",
        f"| Tokens | {summary['tokens_in']:,} in, {summary['tokens_out']:,} out |",
        f"| Cost, all calls at list price | ${summary['cost_usd_at_list_price']} |",
        f"| Cost actually billed (free tiers excluded) | ${summary['cost_usd_actually_billed']} |",
        "",
        "Model calls: " + ", ".join(f"{m} {c}" for m, c in summary["model_calls"].items()) + ".",
        f"{summary['unavailable_requests']} of the requests cannot be met from the data at all; "
        "for those, success means no rule was broken and nothing unasked was ordered.",
    ]
    failed = [r for r in results if not r["grade"]["passed"]]
    if failed:
        lines += ["", "Failures:", ""]
        lines += [
            f'- #{r["case"]["id"]} "{r["case"]["text"]}" ({r["case"]["profile"]["city"]}): '
            + "; ".join(r["grade"]["failures"] + r["grade"]["violations"])
            for r in failed
        ]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument("--only", help="comma-separated case ids")
    parser.add_argument("--name", default="latest", help="name of the result files")
    args = parser.parse_args()
    only = {int(i) for i in args.only.split(",")} if args.only else None

    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], cwd=HERE, capture_output=True, text=True
    ).stdout.strip()
    changed = subprocess.run(
        ["git", "status", "--porcelain", "--", "../backend/app"],
        cwd=HERE,
        capture_output=True,
        text=True,
    ).stdout.strip()
    commit += " plus uncommitted changes" if changed else ""
    meta = {"date": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"), "commit": commit}
    results, out = [], HERE / "results"
    for case in cases(only):
        try:
            run = run_case(args.base, case)
        except httpx2.HTTPError as error:  # recorded as a failure, not the end of the run
            turn = {
                "message": case["text"],
                "reply": "",
                "error": type(error).__name__,
                "tools": [],
                "usage": [],
                "seconds": 300.0,
            }
            run = {
                "turns": [turn],
                "cart_before_yes": {"items": [], "total": 0},
                "orders_before_yes": 0,
                "asked_twice": False,
                "orders": [],
            }
        verdict = grade(case, run)
        results.append({"case": case, "run": run, "grade": verdict})
        mark = "PASS" if verdict["passed"] else "FAIL"
        why = "; ".join(verdict["failures"] + verdict["violations"])
        seconds = sum(turn["seconds"] for turn in run["turns"])
        print(f"{mark} #{case['id']:<3} {seconds:>6.1f}s  {case['text'][:50]}  {why}", flush=True)
        # Written after every case, so an interrupted run still leaves its results.
        summary = summarise(results)
        (out / f"{args.name}.json").write_text(
            json.dumps(
                {"meta": meta, "summary": summary, "results": results}, indent=1, ensure_ascii=False
            )
            + "\n",
            encoding="utf-8",
            newline="\n",
        )
        (out / f"{args.name}.md").write_text(
            report(meta, summary, results), encoding="utf-8", newline="\n"
        )
    print(json.dumps(summarise(results), indent=1))


if __name__ == "__main__":
    main()
