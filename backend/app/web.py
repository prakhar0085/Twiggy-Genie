"""Serve the built React app from the same origin as the API."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

# Paths that belong to the backend. An unknown one is a 404, never the React page.
RESERVED_PREFIXES = ("api", "mcp", "health")


def mount_frontend(app: FastAPI, dist: Path) -> None:
    """Register the catch-all route. Call this after every other route."""
    root = dist.resolve()
    index = root / "index.html"
    if not index.is_file():
        return  # not built yet: in development Vite serves the frontend

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str) -> FileResponse:
        if path.split("/", 1)[0] in RESERVED_PREFIXES:
            raise HTTPException(status_code=404)
        requested = (root / path).resolve()
        if requested.is_relative_to(root) and requested.is_file():
            return FileResponse(requested)
        return FileResponse(index)
