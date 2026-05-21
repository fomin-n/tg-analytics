"""CLI: validate channels.yaml for duplicates.

Usage:
    docker compose exec backend python -m app.workers.validate_channels
"""
import sys

from app.services.channel_config import load_channel_configs


def main() -> None:
    try:
        channels = load_channel_configs()
        print(f"OK — {len(channels)} channels, no duplicates.")
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
