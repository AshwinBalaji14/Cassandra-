# Setup & Learning Guide

A step-by-step path through this repo — for the three of us to follow again,
or for anyone else reproducing it.

## Prerequisites

- Docker + Docker Compose on each of the 3 machines
- Python 3.10+ on whichever machine runs `cassandra-top`
- All 3 machines reachable from each other on the same LAN
- ~30-60 min per learning module if you're working through concepts as you go, more for the internals modules (17-20, 34) where you're expected to inspect files, not just run commands

## Step 1 — Learn the concepts before touching the cluster

Work through [`learning-roadmap.md`](./learning-roadmap.md) in order. It's
structured in 35 modules; don't skip straight to running commands — read the
"Concepts" list for each module first, then run the commands so you know
*why* you're running them.

Rough phases:

1. **Modules 1-9**: cluster basics, CQLSH, keyspaces, tables, CRUD, primary keys,
   data types, collections, static columns. This is the "developer" side —
   you can do all of this against a single node.
2. **Modules 10-16**: secondary indexes, materialized views, TTL, timestamps,
   batches, lightweight transactions, consistency levels. Still mostly
   single-node, but consistency levels start to matter once you have 3.
3. **Modules 17-28 (the ⭐ ones especially)**: the storage engine — write
   path, read path, SSTables, commit log, flush, tombstones, compaction,
   repair, cleanup, snapshots, monitoring, system tables. This is where you
   stop treating Cassandra as "a database with SQL-ish syntax" and start
   understanding it as a distributed storage engine. Don't rush these.
4. **Modules 29-34**: failure testing, token distribution, query tracing,
   performance, filesystem exploration, gossip/hinted handoff/repair
   internals. This is the distributed-systems core — do these against the
   real 3-node cluster (Step 2), not a single node.
5. **Module 35**: the capstone lifecycle exercise — insert, flush, update,
   flush, compare SSTables, delete, inspect tombstones, compact, snapshot,
   kill a node, test consistency levels, repair. Do this once you have the
   cluster up; it's designed to make you watch the filesystem change under
   your own commands.

The "⭐ Most Important Topics" list at the end of the roadmap is the
condensed version if you're short on time — but the internals modules are
exactly what separates "used Cassandra" from "understands Cassandra" in an
interview, so don't cut those first.

## Step 2 — Stand up the real 3-node cluster

One person, one machine, one node each. Full instructions in
[`cluster/SETUP.md`](./cluster/SETUP.md); short version:

```bash
cd cluster/node<N>-<your-name>
cp .env.example .env
# edit .env — set BROADCAST_IP to this machine's real LAN IP
# SEED_IP must be the same across all three (node1/mohan's LAN IP)
docker compose up -d
```

Do this on all three machines, then verify from any one of them:

```bash
docker exec -it <container_name> nodetool status
```

All three should show `UN` (Up/Normal). This can take a minute or two after
the last node joins — gossip needs to propagate.

## Step 3 — Watch it live with `cassandra-top`

Full instructions in [`capstone/README.md`](./capstone/README.md); short version:

```bash
cd capstone
python -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
python -m cassandra_top --contact-points <any-one-node-ip>
```

You should see all 3 nodes listed `UP`, with their datacenter/rack, token
counts, and reachability latency, refreshing every 2 seconds.

## Step 4 — Run the failure/consistency demo

With `cassandra-top` running and watching the cluster:

1. On one machine, `docker stop <container_name>`. Watch that node flip to
   `DOWN` in the dashboard.
2. In `cqlsh` on a surviving node, try reads/writes at `CONSISTENCY ONE` vs
   `CONSISTENCY QUORUM` vs `CONSISTENCY ALL` and note what succeeds and what
   blocks with one node down (`RF=3`, 3 nodes, 1 down).
3. `docker start <container_name>`. Watch it rejoin in the dashboard.
4. Run `nodetool repair` on it and check `nodetool status` / the dashboard
   confirm it's caught up.

This is the sequence worth screen-recording — it's the point where reading
about "quorum consistency" turns into watching it actually behave that way
on hardware you control.

## Step 5 — Write it up

Once you have the dashboard demo and the failure test recorded:

- Fill in `demo/` with the recording/screenshots.
- Use `README.md` as the source for a LinkedIn post: what you built, why a
  real 3-machine cluster instead of local containers, and the one thing that
  surprised you most in the failure test (quorum behavior and hinted handoff
  tend to be the most interesting ones to describe).
