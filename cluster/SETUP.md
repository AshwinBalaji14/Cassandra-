# Cluster Setup — 3 Real Machines, 1 Cassandra Cluster

This isn't three containers on one laptop — each teammate runs one Cassandra 4.1 node
on their own machine, and the three join into a single cluster (`DemoCluster`, `dc1`/`rack1`)
over the LAN. That's what makes the failure-testing and replication demos meaningful:
killing a node means killing an actual separate machine's process, not just a container
next to its peers on the same host.

| Folder | Person | Role |
|---|---|---|
| `node1-mohan/` | Mohan | Seed node |
| `node2-naresh/` | Naresh | Peer node |
| `node3-ashwin/` | Ashwin | Peer node |

## Per-node setup

Each person runs this on their own machine, in their own folder:

```bash
cd cluster/node<N>-<name>
cp .env.example .env
# edit .env: set BROADCAST_IP to this machine's actual LAN IP
# SEED_IP must be the same for all three nodes — mohan's (node1) LAN IP
docker compose up -d
```

All three must be reachable from each other on the LAN (ports 7000, 7001, 7199, 9042).

## Verifying the cluster formed

From any node:

```bash
docker exec -it <container_name> nodetool status
```

You should see all three nodes listed as `UN` (Up/Normal) once gossip has propagated
(can take up to a minute or two after the last node joins).

## Connecting

```bash
docker exec -it <container_name> cqlsh
```

Or from `capstone/`, point `cassandra-top` at any of the three LAN IPs as a contact point —
the driver discovers the rest of the cluster automatically.
