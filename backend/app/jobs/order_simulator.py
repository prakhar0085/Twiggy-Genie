"""Moves orders along in the background.

It queries only while an order is in progress and otherwise sleeps until woken,
so an idle app does not keep a serverless database (Neon) awake.
"""

import asyncio
import contextlib
import logging

from app.db.session import Database
from app.domain.orders.service import advance_due_orders

logger = logging.getLogger(__name__)


class OrderSimulator:
    def __init__(self, database: Database, step_seconds: int) -> None:
        self._database = database
        self._step_seconds = step_seconds
        self._wake = asyncio.Event()

    def wake(self) -> None:
        """Call after placing an order."""
        self._wake.set()

    async def run(self) -> None:
        interval = min(max(self._step_seconds / 4, 0.25), 15)
        while True:
            self._wake.clear()
            try:
                async with self._database.session() as db:
                    busy = await advance_due_orders(db, self._step_seconds)
            except Exception:
                logger.exception("Order simulator failed; retrying")
                busy = True
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._wake.wait(), interval if busy else None)
