"""Live terminal rendering loop for cassandra-top."""

from __future__ import annotations

import time
from datetime import datetime

from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .collector import ClusterCollector, ClusterSnapshot


def _latency_style(latency_ms: float | None) -> str:
    if latency_ms is None:
        return "red"
    if latency_ms < 50:
        return "green"
    if latency_ms < 200:
        return "yellow"
    return "red"


def render(snapshot: ClusterSnapshot, contact_points: list[str], interval: float) -> Group:
    up_count = sum(1 for n in snapshot.nodes if n.is_up)
    total = len(snapshot.nodes)

    header = Text()
    header.append("cassandra-top", style="bold cyan")
    header.append("   cluster: ", style="dim")
    header.append(snapshot.cluster_name, style="white")
    header.append("   keyspaces: ", style="dim")
    header.append(str(snapshot.keyspace_count), style="white")
    header.append("   nodes up: ", style="dim")
    header.append(f"{up_count}/{total}", style="green" if up_count == total else "bold red")
    header.append("   refreshed: ", style="dim")
    header.append(datetime.now().strftime("%H:%M:%S"), style="white")

    table = Table(expand=True, border_style="grey50")
    table.add_column("Status")
    table.add_column("Address")
    table.add_column("DC / Rack")
    table.add_column("Release")
    table.add_column("Tokens", justify="right")
    table.add_column("TCP Latency", justify="right")
    table.add_column("Host ID")

    for node in snapshot.nodes:
        status = Text("UP", style="bold green") if node.is_up else Text("DOWN", style="bold red")
        latency_text = f"{node.tcp_latency_ms:.1f} ms" if node.tcp_latency_ms is not None else "unreachable"
        table.add_row(
            status,
            node.address,
            f"{node.datacenter} / {node.rack}",
            node.release_version,
            str(node.token_count),
            Text(latency_text, style=_latency_style(node.tcp_latency_ms)),
            node.host_id,
        )

    footer = Text(
        f"contact points: {', '.join(contact_points)}   refresh: {interval}s   Ctrl+C to quit",
        style="dim",
    )

    return Group(Panel(header, border_style="cyan"), table, footer)


def run(
    contact_points: list[str],
    port: int,
    interval: float,
    username: str | None = None,
    password: str | None = None,
) -> int:
    console = Console()
    collector = ClusterCollector(contact_points, port=port, username=username, password=password)

    try:
        collector.connect()
    except Exception as exc:  # noqa: BLE001 - top-level CLI error boundary
        console.print(f"[bold red]Failed to connect to cluster:[/bold red] {exc}")
        console.print(f"[dim]Tried contact points: {', '.join(contact_points)}:{port}[/dim]")
        return 1

    try:
        with Live(console=console, refresh_per_second=4, screen=True) as live:
            while True:
                try:
                    snapshot = collector.poll()
                    live.update(render(snapshot, contact_points, interval))
                except Exception as exc:  # noqa: BLE001 - keep the dashboard alive on transient errors
                    live.update(Panel(Text(f"poll error: {exc}", style="bold red"), border_style="red"))
                time.sleep(interval)
    except KeyboardInterrupt:
        pass
    finally:
        collector.close()

    return 0
