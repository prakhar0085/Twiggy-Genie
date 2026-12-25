"""Talk to Genie in the terminal. Start the server first: python -m app

Usage, from backend/:  python -m scripts.chat
"""

import asyncio
import uuid

import httpx2

from app.core.config import get_settings
from app.core.loop import loop_factory
from app.db.session import Database
from app.genie.conversation import Conversation
from app.genie.llm import build_model
from app.genie.service import Genie

PROFILE = {"diet": "veg", "allergens": ["peanuts"], "city": "Bengaluru", "budget": 500}


async def main() -> None:
    settings = get_settings()
    base = settings.mcp_url.removesuffix("/mcp")
    token = httpx2.post(f"{base}/api/eval/token", json=PROFILE, timeout=30).json()["token"]
    me = httpx2.get(
        f"{base}/api/me/profile", headers={"Authorization": f"Bearer {token}"}, timeout=30
    ).json()
    database = Database(settings)
    genie = Genie(database, build_model(settings), settings.mcp_url)
    print(f"Test user: {PROFILE}. Empty line to quit.")
    conversation = Conversation()
    try:
        while text := input("\nYou: ").strip():
            turn = await genie.reply(uuid.UUID(me["id"]), conversation, text)
            for message in turn.messages:
                for call in getattr(message, "tool_calls", []):
                    print(f"  [tool] {call['name']} {call['args']}")
            conversation = turn.conversation
            print(f"Genie: {turn.reply}")
    finally:
        await database.dispose()


if __name__ == "__main__":
    asyncio.run(main(), loop_factory=loop_factory)
