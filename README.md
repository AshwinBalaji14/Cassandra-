# Apache Cassandra — Distributed Systems Deep Dive

A hands-on study of Apache Cassandra, built around a real multi-node cluster
rather than a single local instance. The goal was to understand distributed
database internals — replication, consistency, gossip, failure handling — by
operating them directly instead of just reading about them.

## What's in this repo

| Folder | What it is |
|---|---|
| [`learning-roadmap.md`](./learning-roadmap.md) | A 35-module curriculum covering Cassandra from CQL basics through storage-engine internals |
| [`cluster/`](./cluster/) | Docker Compose configs for a 3-node Cassandra cluster running across 3 separate physical machines on the same LAN |
| [`capstone/`](./capstone/) | [`cassandra-top`](./capstone/README.md) — a terminal dashboard built from scratch to monitor cluster status, ring topology, and node health live |
| [`GUIDE.md`](./GUIDE.md) | Step-by-step instructions to reproduce the full setup |
| [`cassandra-deep-dive-guide.md`](./cassandra-deep-dive-guide.md) | Reference notes on Cassandra's architecture and storage engine |
| `demo/` | Logs and evidence from failure and consistency-level testing |

## Why a real multi-machine cluster

Concepts like the gossip protocol, hinted handoff, quorum consistency, and
replica failure are easy to read about and easy to fake with containers
co-located on one host. Running one Cassandra node per machine, joined into
a single cluster over the LAN, means that stopping a node stops an actual
separate machine's process — so the failure and consistency-level testing
here is against a genuinely distributed system, not a simulation of one.

## What I built

1. **Worked through Cassandra systematically** — starting with CQL, data
   modeling, and CRUD operations, then moving into the storage engine
   (write path, read path, SSTables, commit log, compaction, tombstones,
   repair) and finally cluster internals (gossip, hinted handoff, token
   distribution, consistency levels).
2. **Stood up a real 3-node cluster** using Docker Compose, with each node
   running on its own physical machine and joined into a single ring over
   the LAN — configured via `.env`-driven broadcast/seed addressing so each
   node advertises its real network identity.
3. **Built `cassandra-top`**, a terminal dashboard that polls the cluster's
   own metadata through the Python driver's control connection and
   displays node status, datacenter/rack, token ownership, and reachability
   latency, refreshing live — no web server, just a `top`/`htop`-style view
   of the ring itself.
4. **Ran failure and consistency testing** against the live cluster: killing
   a node and watching gossip mark it down in the dashboard, comparing read
   behavior at `ONE` / `QUORUM` / `ALL` consistency with a node down,
   restarting the node, and confirming it caught up via repair.

See [`GUIDE.md`](./GUIDE.md) for the full walkthrough, or
[`capstone/README.md`](./capstone/README.md) for details on the monitoring
tool.
