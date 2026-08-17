"""CLI entry point: python -m cassandra_top [options]"""

from __future__ import annotations

import argparse
import os
import sys

from .app import run


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="cassandra-top",
        description="Live terminal dashboard for a Cassandra cluster.",
    )
    parser.add_argument(
        "--contact-points",
        default=os.environ.get("CASSANDRA_CONTACT_POINTS", "172.16.8.113"),
        help="Comma-separated contact point IPs/hostnames "
        "(default: $CASSANDRA_CONTACT_POINTS or 172.16.8.113)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("CASSANDRA_PORT", "9042")),
        help="Native protocol port (default: 9042)",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=2.0,
        help="Refresh interval in seconds (default: 2)",
    )
    parser.add_argument("--username", default=os.environ.get("CASSANDRA_USERNAME"))
    parser.add_argument("--password", default=os.environ.get("CASSANDRA_PASSWORD"))
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    contact_points = [cp.strip() for cp in args.contact_points.split(",") if cp.strip()]
    return run(contact_points, args.port, args.interval, args.username, args.password)


if __name__ == "__main__":
    sys.exit(main())
