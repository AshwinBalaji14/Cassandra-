# Cassandra Deep-Dive: Internals + Real-World Use Cases (Executable Walkthrough)

You already know SQL and the basic CQL commands. This guide skips the syntax tour and goes
straight at **why Cassandra behaves the way it does**, mapped to **real use cases**, with a
**one-command-at-a-time** flow so you run something, look at the filesystem/output, and only
then move on.

---

## Part 0 — The Mental Model (read this before running anything)

Forget "table" for a second. Think of Cassandra as **an append-only log with a background
merge job**. This single idea explains almost every module in your roadmap.

```
WRITE                                   READ
  |                                       |
  v                                       v
Commit Log (WAL, disk, sequential)   Bloom Filter (is key maybe here?)
  |                                       |
  v                                       v
Memtable (in-memory, sorted, RAM)    Key Cache / Row Cache
  |  (fills up)                           |
  v                                       v
Flush -> SSTable (immutable file)    Merge Memtable + all relevant SSTables
  |                                       |
  v                                       v
Compaction (merges old SSTables,     Return latest version per column
   drops tombstones/old versions)    (last-write-wins by timestamp)
```

**Nothing is ever updated in place.** An `UPDATE` is a new write with a newer timestamp.
A `DELETE` is a new write too — a special marker called a **tombstone**. Cassandra always
writes; it never seeks-and-overwrites. That's *why* it's fast at massive write throughput
(sequential disk I/O) and *why* reads can be more expensive (it may have to merge several
files to find the truth).

If you've done data engineering: this is the same idea as an **append-only event log +
periodic batch compaction**, like Kafka + compacted topics, or how Parquet/Delta/Iceberg
handle updates via new files + compaction instead of in-place row edits.

---

## Part 1 — Real-World Use Case Map

Keep this table open while you work through the modules. Every CQL concept below exists to
solve one of these problems.

| Concept | What it actually is | Real use case |
|---|---|---|
| Partition key | Determines which node(s) own the data (via hashing) | `sensor_id` for IoT — all readings for one sensor land together, so "give me sensor X's last hour" is a single-node read |
| Clustering key | Sort order *within* a partition | `order_ts` within `customer_id` — get a customer's order history pre-sorted, no `ORDER BY` scan needed |
| Composite partition key | Spreads one logical entity across more physical partitions | `(country, state)` for retail store data — avoids one giant "hot" partition for a huge country |
| Static column | One value shared by an entire partition | `capital` per `country` — like a "header" row, avoids repeating the same value on every clustering row |
| TTL | Auto-expiring data | Session tokens, OTPs, rate-limit counters — data that should vanish, no cron job needed |
| Lightweight Transactions (`IF NOT EXISTS`) | Compare-and-set via Paxos | Reserve a username, prevent overselling one unit of limited inventory |
| Materialized View | Cassandra maintains a second table for you, keyed differently | "find order by product_id" when your base table is keyed by `customer_id` |
| Secondary Index | Index on a non-partition column | Low-cardinality lookups only (e.g. `status = 'PENDING'`) — **not** a general-purpose index like SQL |
| Consistency Level | How many replicas must ack before success | `QUORUM` for financial writes, `ONE` for high-throughput telemetry where losing a point is fine |
| Tombstone | Delete marker, not a real deletion | Understanding this explains why "delete everything" workloads can degrade Cassandra if compaction can't keep up |
| Compaction | Background merge of SSTables | Why storage doesn't grow forever, and why old versions/tombstones eventually disappear |
| Repair | Fixes replicas that missed writes (node was down, network blip) | Standard weekly maintenance job in every production cluster |
| Hinted Handoff | Coordinator remembers writes for a temporarily-down replica | Why a 30-second network blip usually self-heals without a manual repair |

---

## Part 2 — Your Environment (already up, no changes needed)

You're not running the single-host lab-compose most tutorials use — you have **one real
node per machine**, each with its own `.env` (`NODE_NAME`, `SEED_IP`, `BROADCAST_IP`),
talking over LAN, using `GossipingPropertyFileSnitch`. That's a materially better setup for
this walkthrough: when you kill a node in Step 11, it's a real host leaving the ring, not a
container on the same box as everything else.

A couple of things worth knowing about your compose file specifically, since they change how
you'll run commands below:

- **One container per host** — so on this machine (`cassandra3`), you don't pick a node name
  in `docker exec`, there's only one container. Set it once so every command below just works:
  ```bash
  export NODE=$(docker ps --format '{{.Names}}' | head -1)   # or just: export NODE=cassandra3
  ```
  Everywhere below, `docker exec -it $NODE ...` in a generic tutorial becomes
  `docker exec -it $NODE ...` for you.
- **`CASSANDRA_SEEDS: ${SEED_IP}`** — only cassandra1 (the seed) should point at itself;
  cassandra2/cassandra3 point at cassandra1's `BROADCAST_IP`. Your `_env` here has
  `SEED_IP=172.16.8.31` — confirm that's actually cassandra1's LAN IP, not this box's.
- **Volumes are named (`cassandra-data`), not bind-mounted** — the `find`/`ls` filesystem
  commands below still work fine via `docker exec`, you just won't see the data files from
  the host filesystem directly (no bind mount to e.g. `/mnt/cassandra-data`).

Confirm the ring first, from any one of the three machines:

```bash
docker exec -it $NODE nodetool status
```

**What you're looking for:** three `UN` (Up/Normal) rows, each with a *different* real LAN
IP (their `BROADCAST_IP`), all in `dc1`/`rack1`. That list is gossip-derived — every node
learned about the other two via the **gossip protocol** talking to the seed, not from a
central coordinator. This is *why* Cassandra has no single point of failure at the
control-plane level, and it's the same reason a 3-machine cluster like yours can survive
losing any one physical host.

If `nodetool status` shows fewer than 3 `UN` rows, fix that before continuing — the rest of
this walkthrough assumes real cross-node replication is working (RF=3 later on Step 2).

---

## Part 3 — Step-by-Step Walkthrough (execute in order)

Each step: **command → what to look at → why it matters**.

### Step 1 — Connect

```bash
docker exec -it $NODE cqlsh
```

### Step 2 — Create a keyspace with real replication reasoning

```sql
CREATE KEYSPACE iot
WITH replication = {'class':'SimpleStrategy','replication_factor':3};
USE iot;
```

*Real use case:* an IoT platform ingesting sensor readings. RF=3 means every reading exists
on 3 of the 3 nodes here — fine for a lab, but in production you'd use
`NetworkTopologyStrategy` per-datacenter.

### Step 3 — Model for the access pattern, not for normalization

```sql
CREATE TABLE sensor_readings (
  sensor_id TEXT,
  reading_time TIMESTAMP,
  temperature DOUBLE,
  humidity DOUBLE,
  PRIMARY KEY (sensor_id, reading_time)
) WITH CLUSTERING ORDER BY (reading_time DESC);
```

This is the single most important habit to build: **`sensor_id` is the partition key** (all
readings for one sensor live together, on the same node), and **`reading_time` is the
clustering key** (rows are physically stored sorted by time already). "Give me sensor `A1`'s
last 100 readings" becomes a single-partition, pre-sorted read — no scatter-gather, no
`ORDER BY` cost.

### Step 4 — Write, then watch the commit log

```sql
INSERT INTO sensor_readings (sensor_id, reading_time, temperature, humidity)
VALUES ('A1', toTimestamp(now()), 22.5, 40.1);
```

```bash
docker exec -it $NODE ls /var/lib/cassandra/commitlog
```

*What just happened:* the write hit the commit log (sequential disk append, this is your
crash-recovery WAL) and the memtable (in-memory) simultaneously. Nothing has been written to
an SSTable yet — if you crash right now, Cassandra replays the commit log on restart.

### Step 5 — Force the memtable to disk and see the SSTable appear

```bash
docker exec -it $NODE nodetool flush iot sensor_readings
docker exec -it $NODE find /var/lib/cassandra/data/iot -name "*Data.db"
```

You now have an **immutable** file on disk. This is the moment "write path" becomes real
instead of a diagram. In production, flush also happens automatically once the memtable hits
a size threshold — you're just forcing it early so you can observe it.

### Step 6 — Look inside the SSTable

```bash
docker exec -it $NODE bash -lc \
  "sstabledump /var/lib/cassandra/data/iot/sensor_readings-*/nb-1-big-Data.db | head -40"
```

You'll see your row as raw structured data, with a **timestamp** on it. That timestamp is
what powers last-write-wins conflict resolution — it's *the* mechanism, not an implementation
detail.

### Step 7 — Update, flush again, and compare

```sql
UPDATE sensor_readings SET temperature = 23.9
WHERE sensor_id='A1' AND reading_time = <same timestamp from step 4>;
```

```bash
docker exec -it $NODE nodetool flush iot sensor_readings
docker exec -it $NODE find /var/lib/cassandra/data/iot -name "*Data.db"
```

Notice: a **second** SSTable file appears. The old one still has `22.5`. Nothing was
overwritten. A `SELECT` right now has to merge both files and pick the row with the higher
timestamp. This is the direct cost side of the append-only design — reads get more expensive
until compaction cleans things up.

### Step 8 — Delete and inspect the tombstone

```sql
DELETE FROM sensor_readings WHERE sensor_id='A1' AND reading_time = <timestamp>;
```

```bash
docker exec -it $NODE nodetool flush iot sensor_readings
docker exec -it $NODE bash -lc \
  "sstabledump /var/lib/cassandra/data/iot/sensor_readings-*/nb-3-big-Data.db | grep -A3 deletion"
```

*Real-world relevance:* if your application does bulk deletes constantly (e.g. a queue table
where every processed row gets deleted), you can accumulate tombstones faster than compaction
removes them, and reads slow down or even fail past a threshold. This single mechanic is
behind a large fraction of real Cassandra production incidents — worth internalizing early.

### Step 9 — Compact and confirm the mess gets cleaned up

```bash
docker exec -it $NODE nodetool compact iot sensor_readings
docker exec -it $NODE find /var/lib/cassandra/data/iot -name "*Data.db"
```

Multiple small SSTables → one merged SSTable. Old versions and tombstoned rows are dropped
(once past `gc_grace_seconds`, 10 days by default — the safety window that lets deletes
propagate to replicas before being purged for good).

### Step 10 — TTL, the "self-cleaning" pattern

```sql
INSERT INTO sensor_readings (sensor_id, reading_time, temperature, humidity)
VALUES ('A1', toTimestamp(now()), 99.9, 10.0) USING TTL 30;
```

Wait 35 seconds, then:

```sql
SELECT * FROM sensor_readings WHERE sensor_id='A1';
```

The row is gone from query results — but internally it became a tombstone the moment the TTL
expired, and it still needs compaction to physically disappear. *Real use case:* session
tokens, OTP codes, or a rate-limiter table — you get automatic expiry without a scheduled
cleanup job.

### Step 11 — Consistency levels, felt not just read about

```sql
CONSISTENCY QUORUM;
SELECT * FROM sensor_readings WHERE sensor_id='A1';
```

Now kill a node and try again — since your three nodes live on **separate machines**, you
can't `docker stop` a peer from this host. SSH into the cassandra2 machine and run:

```bash
docker stop cassandra2   # run this ON the cassandra2 host, not on cassandra3
```

(No SSH access to that box? `docker network disconnect` or `iptables -A INPUT -p tcp --dport
7000 -j DROP` on this host achieves the same "peer unreachable" effect for the exercise —
just remember to undo it in Step 12.)

```sql
CONSISTENCY ALL;
SELECT * FROM sensor_readings WHERE sensor_id='A1';
```

This one should **fail** — `ALL` needs every replica up. Now:

```sql
CONSISTENCY QUORUM;
SELECT * FROM sensor_readings WHERE sensor_id='A1';
```

This should **succeed** — with RF=3, quorum is 2, and you still have 2 nodes up.
*Real use case:* `QUORUM` writes/reads for money movements (correctness matters more than
latency); `ONE` for high-volume telemetry (throughput matters more, occasional staleness is
fine).

### Step 12 — Bring the node back and repair

```bash
docker start cassandra2   # back on the cassandra2 host
docker exec -it $NODE nodetool repair iot sensor_readings   # run from any node
```

While `cassandra2` was down, any writes at `QUORUM`/`ONE` still succeeded (2 nodes were
enough), but `cassandra2` missed them. `nodetool repair` runs a **Merkle tree** comparison
between replicas and streams over the missing data. In production this is a routine job
(often weekly), not a break-glass action.

### Step 13 — Snapshot (your actual backup mechanism)

```bash
docker exec -it $NODE nodetool snapshot iot
docker exec -it $NODE find /var/lib/cassandra/data/iot -name "snapshots" -type d
```

A snapshot is just **hard links** to existing SSTable files — near-instant, near-zero extra
space, because remember: SSTables are already immutable. This is why Cassandra backups are
cheap compared to databases that mutate files in place.

### Step 14 — Lightweight Transaction, the "no overselling" pattern

```sql
CREATE TABLE inventory (item_id TEXT PRIMARY KEY, qty INT);
INSERT INTO inventory (item_id, qty) VALUES ('sku-1', 1);

-- two "concurrent" customers trying to buy the last unit:
UPDATE inventory SET qty = 0 WHERE item_id='sku-1' IF qty = 1;
UPDATE inventory SET qty = 0 WHERE item_id='sku-1' IF qty = 1;
```

The second statement returns `[applied] = False` — Paxos ensured only one of them won.
*Real use case:* claiming the last seat, the last inventory unit, or a unique username,
without a race condition.

---

## Part 4 — Python (since you'll actually query this from pandas/notebooks)

```bash
pip install cassandra-driver pandas
```

```python
from cassandra.cluster import Cluster
import pandas as pd

cluster = Cluster(["<any node's BROADCAST_IP, e.g. 172.16.8.31>"], port=9042)  # or 127.0.0.1 if running on one of the nodes themselves
session = cluster.connect("iot")

rows = session.execute("SELECT * FROM sensor_readings WHERE sensor_id = 'A1'")
df = pd.DataFrame(rows.current_rows if hasattr(rows, "current_rows") else list(rows))
print(df)

# batched / prepared insert — the pattern you actually want at any real volume
insert_stmt = session.prepare(
    "INSERT INTO sensor_readings (sensor_id, reading_time, temperature, humidity) "
    "VALUES (?, ?, ?, ?)"
)
from datetime import datetime
session.execute(insert_stmt, ("A1", datetime.utcnow(), 21.0, 55.0))

cluster.shutdown()
```

Notes for a data-science workflow:
- Use `session.prepare()` for anything you run more than once — it skips query parsing on
  every call and is the standard pattern for bulk ingestion.
- For large pulls, page manually (`session.execute(stmt, ...)` returns an iterator already —
  don't `SELECT *` a huge partition into memory at once without checking size first).
- For genuinely large exports, `nodetool` + `sstabledump`/`COPY TO` CSV or Spark's Cassandra
  connector are the standard tools — the Python driver is best for targeted queries, not bulk
  analytics extraction.

---

## Part 5 — `nodetool` cheat-sheet, mapped to the mental model

| Command | What it's actually telling you |
|---|---|
| `nodetool status` | Gossip-derived cluster membership and load per node |
| `nodetool flush` | Force memtable → SSTable |
| `nodetool compact` | Force SSTable merge |
| `nodetool compactionstats` | Is compaction keeping up with writes right now |
| `nodetool tablestats` / `cfstats` | Read/write latency, SSTable count — health check |
| `nodetool repair` | Reconcile replicas via Merkle tree diff |
| `nodetool snapshot` | Hard-link backup |
| `nodetool ring` | Token ranges — who owns which hash range |
| `nodetool gossipinfo` | Raw gossip state per node |
| `nodetool getendpoints` | Given a key, which physical nodes own it right now |

---

## Suggested order to actually run this

1. Part 2 (env) → 2. Steps 1–9 (write path, one sitting) → 3. Steps 10–14 (a second sitting,
covers TTL/consistency/repair/snapshots/LWT) → 4. Part 4 if you want the Python side → 5.
Re-read Part 1's use-case table — it should now click differently than it did before you ran
anything.
