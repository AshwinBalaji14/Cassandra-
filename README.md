# Learning Cassandra — A Data Science Team's Data Engineering Detour

Three of us — Ashwin, Naresh, and Mohan — work as a data
science team. As part of prepping for a move into data engineering, we picked
Apache Cassandra as a deep dive: a wide-column, peer-to-peer distributed
database that's a staple of data engineering interviews and production
systems, and a good vehicle for actually understanding distributed-systems
concepts (replication, consistency, gossip, failure handling) instead of just
reading about them.

This repo is the record of that: what we learned, how we set it up, and a
small tool we built to watch the cluster's internals live.

## What's here

| Folder | What it is |
|---|---|
| [`learning-roadmap.md`](./learning-roadmap.md) | The 35-module curriculum we worked through, architecture to internals |
| [`cluster/`](./cluster/) | Docker Compose configs for a **real 3-node cluster across our 3 machines** — not 3 containers on one laptop |
| [`capstone/`](./capstone/) | [`cassandra-top`](./capstone/README.md) — a terminal dashboard we built to watch the cluster's node status, ring, and failures live |
| [`GUIDE.md`](./GUIDE.md) | Step-by-step: how to reproduce this setup and work through it yourself |
| `demo/` | Evidence from our failure/consistency testing |

## Why a 3-machine cluster, not 3 containers

Distributed systems concepts — gossip protocol, hinted handoff, quorum
consistency, replica failure — are easy to read about and easy to fake with
containers on one host. Running one Cassandra node per person, on three
separate physical machines on the same LAN, joined into one cluster, meant
that killing a node meant killing an actual separate machine's process. The
failure and consistency-level testing in this repo is against a real
distributed system, not a simulation of one.

## The approach

1. Worked through the [roadmap](./learning-roadmap.md) module by module: CQL
   basics and data modeling first, then the storage engine and cluster
   internals (write path, read path, SSTables, compaction, repair, gossip).
2. Stood up the [3-node cluster](./cluster/) for real, one node per machine.
3. Built [`cassandra-top`](./capstone/) to watch it — node up/down, ring
   token ownership, reachability — refreshed live in a terminal.
4. Used the dashboard to run and observe a failure scenario: stop a node,
   watch gossip mark it down, test read behavior at different consistency
   levels, restart it, watch repair.

See [`GUIDE.md`](./GUIDE.md) for the full walkthrough if you want to
reproduce or learn from this yourself.
