"""Polls a live Cassandra cluster for node/ring state via the driver's control connection."""

from __future__ import annotations

import socket
import time
from dataclasses import dataclass, field

from cassandra.io.asyncioreactor import AsyncioConnection  # noqa: F401 - must import before cassandra.cluster (see connect())

from cassandra.auth import PlainTextAuthProvider
from cassandra.cluster import Cluster
from cassandra.policies import RoundRobinPolicy


@dataclass
class NodeSnapshot:
    address: str
    datacenter: str
    rack: str
    is_up: bool
    release_version: str
    host_id: str
    token_count: int
    tcp_latency_ms: float | None


@dataclass
class ClusterSnapshot:
    cluster_name: str
    keyspace_count: int
    nodes: list[NodeSnapshot] = field(default_factory=list)


class ClusterCollector:
    """Wraps a driver Cluster/Session and turns its metadata into a plain snapshot each poll."""

    def __init__(self, contact_points, port=9042, username=None, password=None):
        self.contact_points = contact_points
        self.port = port
        self._cluster: Cluster | None = None
        auth_provider = None
        if username and password:
            auth_provider = PlainTextAuthProvider(username=username, password=password)
        self._auth_provider = auth_provider

    def connect(self) -> None:
        self._cluster = Cluster(
            contact_points=self.contact_points,
            port=self.port,
            load_balancing_policy=RoundRobinPolicy(),
            auth_provider=self._auth_provider,
            # driver's default (libev/asyncore) needs a C extension or the
            # asyncore module, which Python 3.12 removed; asyncio always works.
            connection_class=AsyncioConnection,
        )
        self._cluster.connect()

    def close(self) -> None:
        if self._cluster is not None:
            self._cluster.shutdown()

    @staticmethod
    def _is_local_address(address: str) -> bool:
        """True if `address` is one of this machine's own IPs.

        Windows/Docker Desktop (WSL2 backend) can't hairpin a published port back to the
        same box via its LAN-facing IP, so a node running on this machine looks DOWN to
        itself even though peers reach it fine. Detect that case (UDP connect triggers a
        route lookup without sending a packet) so the self-probe can go over loopback instead.
        """
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            try:
                probe.connect((address, 1))
                local_ip = probe.getsockname()[0]
            except OSError:
                return False
        return local_ip == address

    @staticmethod
    def _tcp_latency_ms(address: str, port: int, timeout: float = 1.0) -> float | None:
        """Best-effort reachability probe: raw TCP connect time to the native protocol port.

        This is a proxy for query latency, not a measurement of it -- getting per-host
        query latency out of the driver requires routing individual queries to specific
        hosts, which is more machinery than a dashboard needs.
        """
        start = time.perf_counter()
        try:
            with socket.create_connection((address, port), timeout=timeout):
                pass
        except OSError:
            return None
        return (time.perf_counter() - start) * 1000

    def poll(self) -> ClusterSnapshot:
        if self._cluster is None:
            self.connect()
        assert self._cluster is not None

        metadata = self._cluster.metadata

        token_counts: dict[str, int] = {}
        token_map = metadata.token_map
        if token_map is not None:
            for _token, host in token_map.token_to_host_owner.items():
                token_counts[host.address] = token_counts.get(host.address, 0) + 1

        nodes = []
        for host in metadata.all_hosts():
            is_local = self._is_local_address(host.address)
            probe_address = "127.0.0.1" if is_local else host.address
            latency = self._tcp_latency_ms(probe_address, self.port)
            nodes.append(
                NodeSnapshot(
                    address=host.address,
                    datacenter=host.datacenter or "-",
                    rack=host.rack or "-",
                    is_up=bool(host.is_up) or (is_local and latency is not None),
                    release_version=host.release_version or "-",
                    host_id=str(host.host_id) if host.host_id else "-",
                    token_count=token_counts.get(host.address, 0),
                    tcp_latency_ms=latency,
                )
            )
        nodes.sort(key=lambda n: n.address)

        return ClusterSnapshot(
            cluster_name=metadata.cluster_name or "unknown",
            keyspace_count=len(metadata.keyspaces),
            nodes=nodes,
        )
