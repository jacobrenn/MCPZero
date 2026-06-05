import argparse
import logging
import os
from pathlib import Path

import uvicorn

from src.paths import IDENTITIES_PATH, POLICIES_PATH


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mcp-gateway",
        description="Run the MCP Zero Trust Gateway API server.",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Host interface to bind to. Default: 127.0.0.1",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port to listen on. Default: 8000",
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable Uvicorn auto-reload for development.",
    )
    parser.add_argument(
        "--log-level",
        default="info",
        choices=("critical", "error", "warning", "info", "debug", "trace"),
        help="Uvicorn log level. Default: info",
    )
    parser.add_argument(
        "--identities",
        default=str(IDENTITIES_PATH),
        help=f"Path to identities YAML. Default: {IDENTITIES_PATH}",
    )
    parser.add_argument(
        "--policies",
        default=str(POLICIES_PATH),
        help=f"Path to policies YAML. Default: {POLICIES_PATH}",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()

    identities_path = str(Path(args.identities).expanduser().resolve())
    policies_path = str(Path(args.policies).expanduser().resolve())

    logging.basicConfig(
        level=getattr(logging, args.log_level.upper(), logging.INFO),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    print("Starting MCP Zero Trust Gateway")
    print(f"  host:       {args.host}")
    print(f"  port:       {args.port}")
    print(f"  reload:     {args.reload}")
    print(f"  identities: {identities_path}")
    print(f"  policies:   {policies_path}")

    os.environ["MCP_IDENTITIES_PATH"] = identities_path
    os.environ["MCP_POLICIES_PATH"] = policies_path

    uvicorn.run(
        "src.gateway.api:create_app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level=args.log_level,
        factory=True,
        app_dir=str(Path(__file__).resolve().parent),
        env_file=None,
    )


if __name__ == "__main__":
    main()
