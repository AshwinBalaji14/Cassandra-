# cassandra-top

A live terminal dashboard for a Cassandra cluster. Polls the cluster's own
metadata (via the driver's control connection) every few seconds and shows
node status, datacenter/rack, release version, token ownership, and TCP
reachability latency — refreshed in place, like `top`/`htop` but for a
Cassandra ring.

No web server, no React — just a terminal, because the point is watching the
cluster itself (gossip propagating a node coming back up, the ring
re-forming after a failure), not building a UI.

## Setup

```bash
cd capstone
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

## Run

```bash
python -m cassandra_top --contact-points 172.16.8.31,172.16.8.63,172.16.8.113
```

You only need to name one reachable node as a contact point — the driver
discovers the rest of the ring automatically. Flags:

| Flag | Default | Meaning |
|---|---|---|
| `--contact-points` | `127.0.0.1` (or `$CASSANDRA_CONTACT_POINTS`) | Comma-separated node IPs/hostnames |
| `--port` | `9042` | Native protocol port |
| `--interval` | `2` | Refresh interval, seconds |
| `--username` / `--password` | none | If auth is enabled on the cluster |

Ctrl+C to quit.

## What the columns mean

- **Status** — `UP`/`DOWN` as seen by the driver's gossip-derived view of the ring.
- **Tokens** — how many tokens (vnodes) that host owns in the ring, from the driver's token map.
- **TCP Latency** — raw TCP connect time to the node's native protocol port. This is a
  reachability proxy, not real query latency — getting genuine per-host query latency
  would mean routing individual CQL queries to specific hosts, which is more machinery
  than a status dashboard needs.

## Using it for the failure demo

1. Start `cassandra-top` pointed at all three nodes.
2. On one machine: `docker stop <container_name>`.
3. Watch that node flip to `DOWN` in the dashboard as gossip propagates the failure
   (can take up to ~10-20s).
4. `docker start <container_name>` and watch it rejoin.

This is the moment worth recording (screen capture or GIF) for the writeup — it's
the dashboard actually observing distributed-systems behavior, not just static output.

## Troubleshooting

**`DependencyException: Unable to load a default connection class`** —
`cassandra-driver` picks its async I/O backend at import time, and its only
built-in defaults are a libev C extension (not built by default) or the
stdlib `asyncore` module (removed in Python 3.12). `requirements.txt`
includes `pyasyncore`, a backport that restores it — if you see this error,
you likely installed dependencies into a different environment than the one
you're running from. Re-run `pip install -r requirements.txt` in the active venv.

**`Failed to connect to cluster: ... timed out`** — the contact point isn't
reachable. Confirm the node's `docker compose up` is running and that ports
9042/7000/7001/7199 are open between your machine and the node (see
`../cluster/SETUP.md`).
