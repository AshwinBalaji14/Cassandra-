
---

# Cassandra Complete Learning Roadmap

---

# Module 1 - Cluster Setup

## Concepts

* Cassandra Architecture
* Peer-to-Peer Architecture
* Nodes
* Cluster
* Datacenter
* Rack
* Seed Nodes
* Gossip Protocol
* Virtual Nodes (vnodes)

## Commands

```bash
docker compose up -d
```

```bash
docker ps
```

```bash
docker exec -it cassandra1 bash
```

```bash
nodetool status
```

```bash
nodetool ring
```

```bash
nodetool info
```

---

# Module 2 - CQLSH

## Concepts

* Connect to Cassandra
* CQL Basics
* Schema

## Commands

```bash
cqlsh
```

```sql
SHOW VERSION;
```

```sql
DESCRIBE CLUSTER;
```

```sql
DESCRIBE KEYSPACES;
```

```sql
HELP;
```

---

# Module 3 - Keyspaces

## Concepts

* Namespace
* Replication Strategy
* Replication Factor

## Commands

```sql
CREATE KEYSPACE demo
WITH replication={
'class':'SimpleStrategy',
'replication_factor':3
};
```

```sql
USE demo;
```

```sql
DESCRIBE KEYSPACE demo;
```

```sql
DROP KEYSPACE demo;
```

---

# Module 4 - Tables

## Concepts

* Table
* Columns
* Data Types
* Primary Key

## Commands

```sql
CREATE TABLE users(
id INT PRIMARY KEY,
name TEXT,
age INT
);
```

```sql
DESCRIBE TABLE users;
```

```sql
DROP TABLE users;
```

```sql
TRUNCATE users;
```

---

# Module 5 - CRUD Operations

## Concepts

* Insert
* Read
* Update
* Delete
* Upsert Behavior

## Commands

```sql
INSERT INTO users (id, name, age) VALUES (1, 'John', 30);
```

```sql
SELECT * FROM users;
```

```sql
SELECT * FROM users WHERE id=1;
```

```sql
UPDATE users
SET age=35
WHERE id=1;
```

```sql
DELETE FROM users
WHERE id=1;
```

---

# Module 6 - Primary Keys

## Concepts

* Partition Key
* Clustering Key
* Composite Key
* Compound Key

## Commands

```sql
CREATE TABLE orders(
customer_id INT,
order_id INT,
amount INT,
PRIMARY KEY(customer_id,order_id)
);
```

Composite Partition

```sql
PRIMARY KEY((country,state),city)
```

---

# Module 7 - Data Types

## Concepts

* Primitive Types
* UUID
* Timestamp
* Collections

## Commands

```sql
LIST<TEXT>
```

```sql
SET<TEXT>
```

```sql
MAP<TEXT,TEXT>
```

---

# Module 8 - Collections

## Commands

```sql
CREATE TABLE students(
id INT PRIMARY KEY,
subjects LIST<TEXT>
);
```

```sql
INSERT INTO students
VALUES(1,['Math','Physics']);
```

```sql
UPDATE students
SET subjects=subjects+['Chemistry']
WHERE id=1;
```

---

# Module 9 - Static Columns

## Concepts

* Static Data

## Commands

```sql
CREATE TABLE users(
country TEXT,
user TEXT,
capital TEXT STATIC,
PRIMARY KEY(country,user)
);
```

---

# Module 10 - Secondary Index

## Concepts

* Index
* Query Non Primary Keys

## Commands

```sql
CREATE INDEX
ON users(name);
```

```sql
DESCRIBE INDEXES;
```

---

# Module 11 - Materialized Views

## Concepts

* Alternate Query Pattern

## Commands

```sql
CREATE MATERIALIZED VIEW users_by_name AS
SELECT *
FROM users
WHERE name IS NOT NULL
AND id IS NOT NULL
PRIMARY KEY(name,id);
```

---

# Module 12 - TTL

## Concepts

* Expiring Data

## Commands

```sql
INSERT INTO users(id,name)
VALUES(10,'Temp')
USING TTL 60;
```

---

# Module 13 - Timestamp

## Commands

```sql
INSERT INTO users(id,name)
VALUES(1,'John')
USING TIMESTAMP 100;
```

---

# Module 14 - Batch

## Concepts

* Batch Writes

## Commands

```sql
BEGIN BATCH

INSERT...

UPDATE...

APPLY BATCH;
```

---

# Module 15 - Lightweight Transactions

## Concepts

* Compare and Set
* Paxos

## Commands

```sql
INSERT INTO users
VALUES(...)
IF NOT EXISTS;
```

```sql
UPDATE users
SET age=40
WHERE id=1
IF age=35;
```

---

# Module 16 - Consistency Levels

## Concepts

* ONE
* TWO
* THREE
* QUORUM
* ALL
* LOCAL_QUORUM

## Commands

```sql
CONSISTENCY ONE;
```

```sql
CONSISTENCY QUORUM;
```

```sql
CONSISTENCY ALL;
```

---

# Module 17 - Write Path ⭐
![alt text](image.png)
## Concepts

* Coordinator
* Partitioner
* Commit Log
* Memtable
* Flush
* SSTable

## Commands

```sql
INSERT...
```

```bash
nodetool flush
```

```bash
ls /var/lib/cassandra/data
```

```bash
sstabledump
```

---

# Module 18 - Read Path ⭐

## Concepts

* Coordinator
* Bloom Filter
* Key Cache
* Row Cache
* Memtable
* SSTable Merge

## Commands

```sql
SELECT...
```

```sql
TRACING ON;
```

```sql
SELECT...
```

---

# Module 19 - SSTables ⭐

## Concepts

* Immutable Files
* Data.db
* Index.db
* Summary.db
* Filter.db

## Commands

```bash
find /var/lib/cassandra/data
```

```bash
sstabledump
```

---

# Module 20 - Commit Log

## Concepts

* WAL
* Crash Recovery

## Commands

```bash
cd /var/lib/cassandra/commitlog
```

```bash
ls
```

---

# Module 21 - Flush

## Concepts

* Memtable Flush
* SSTable Creation

## Commands

```bash
nodetool flush
```

---

# Module 22 - Tombstones

## Concepts

* Delete Marker
* Tombstone

## Commands

```sql
DELETE...
```

```bash
sstabledump
```

---

# Module 23 - Compaction ⭐

## Concepts

* Merge SSTables
* Remove Old Versions
* Remove Tombstones

## Commands

```bash
nodetool compact
```

```bash
nodetool compactionstats
```

---

# Module 24 - Repair

## Concepts

* Replica Synchronization

## Commands

```bash
nodetool repair
```

---

# Module 25 - Cleanup

## Concepts

* Remove Old Data

## Commands

```bash
nodetool cleanup
```

---

# Module 26 - Snapshots

## Concepts

* Backup
* Hard Links

## Commands

```bash
nodetool snapshot
```

```bash
find /var/lib/cassandra/data -name snapshots
```

---

# Module 27 - Monitoring

## Concepts

* Cluster Health
* Performance

## Commands

```bash
nodetool status
```

```bash
nodetool tpstats
```

```bash
nodetool tablestats
```

```bash
nodetool netstats
```

```bash
nodetool gcstats
```

---

# Module 28 - System Tables

## Concepts

* Metadata

## Commands

```sql
SELECT * FROM system.local;
```

```sql
SELECT * FROM system.peers_v2;
```

```sql
SELECT * FROM system_schema.tables;
```

```sql
SELECT * FROM system_schema.columns;
```

---

# Module 29 - Failure Testing ⭐

## Concepts

* Node Failure
* High Availability
* Replication

## Commands

```bash
docker stop cassandra2
```

```bash
nodetool status
```

```bash
docker start cassandra2
```

---

# Module 30 - Token Distribution

## Concepts

* Murmur3Partitioner
* Tokens
* Virtual Nodes

## Commands

```bash
nodetool ring
```

---

# Module 31 - Query Tracing

## Concepts

* Coordinator Flow
* Replica Communication

## Commands

```sql
TRACING ON;
```

```sql
SELECT...
```

```sql
TRACING OFF;
```

---

# Module 32 - Performance

## Concepts

* Bloom Filter
* Compression
* Cache
* Read Latency
* Write Latency

## Commands

```bash
nodetool tablestats
```

```bash
nodetool cfstats
```

---

# Module 33 - File System Exploration ⭐

## Concepts

* Storage Layout

## Commands

```bash
cd /var/lib/cassandra/data
```

```bash
find .
```

```bash
du -sh
```

```bash
ls -lh
```

```bash
sstabledump
```

---

# Module 34 - Advanced Internals

## Concepts

* Gossip Protocol
* Hinted Handoff
* Read Repair
* Anti-Entropy Repair
* Handoff Queue
* Merkle Trees
* Streaming
* Hints
* Vnodes

## Commands

```bash
nodetool gossipinfo
```

```bash
nodetool netstats
```

```bash
nodetool repair
```

---

# Module 35 - Complete Lifecycle (Capstone)

Perform this sequence while observing the filesystem after each step:

1. `INSERT`
2. Check `commitlog/`
3. `nodetool flush`
4. Inspect SSTables with `sstabledump`
5. `UPDATE`
6. Flush again
7. Compare old and new SSTables
8. `SELECT` (observe latest value)
9. `DELETE`
10. Flush
11. Inspect tombstones with `sstabledump`
12. `nodetool compact`
13. Compare SSTables before and after compaction
14. `nodetool snapshot`
15. Inspect the `snapshots/` directory
16. Stop a node with Docker
17. Test reads using different `CONSISTENCY` levels (`ONE`, `QUORUM`, `ALL`)
18. Restart the node and run `nodetool repair`

---

# ⭐ Most Important Topics (Focus Here)

If you're short on time, these are the topics that build the strongest understanding of Cassandra:

1. Cassandra Architecture
2. Partition Key & Data Modeling
3. Write Path (Coordinator → Commit Log → Memtable → Flush → SSTable)
4. Read Path (Bloom Filter → Memtable → SSTables)
5. SSTables and Their File Structure
6. Tombstones and Deletes
7. Compaction
8. Replication Factor
9. Consistency Levels
10. Gossip Protocol
11. Virtual Nodes (vnodes)
12. Repair and Hinted Handoff
13. Snapshots and Backups
14. Failure Scenarios (bringing nodes up/down)
15. Query Tracing (`TRACING ON`) and `nodetool` diagnostics

If you work through these modules in order, you'll cover both the **developer perspective (CQL and data modeling)** and the **database engineer perspective (storage engine, replication, and operations)**. This progression closely matches how Cassandra is typically taught in production engineering environments.


```
nodetool -h localhost getendpoints <keyspace> <cf> <key>
```