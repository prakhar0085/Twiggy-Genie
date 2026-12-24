"""Run the server: python -m app [--reload]"""

import argparse
import os

import uvicorn


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app")
    parser.add_argument("--reload", action="store_true")
    args = parser.parse_args()
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0" if "PORT" in os.environ else "127.0.0.1",
        port=port,
        reload=args.reload,
        loop="app.core.loop:loop_factory",
        proxy_headers=True,
        forwarded_allow_ips="*" if "PORT" in os.environ else None,
    )


if __name__ == "__main__":
    main()
