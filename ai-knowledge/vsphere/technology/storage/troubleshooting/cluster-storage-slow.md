# Cluster Storage slow

## Symptom
- Many VMs of one cluster show high disk latency, or the disk rows of Cluster Performance (%) are yellow or worse.
- Started from the Storage slow step of [`vsphere/object-types/cluster/cluster-slow`](../../../object-types/cluster/cluster-slow.md), or from step 3 of [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](esxi-storage-slow.md) when several hosts show the same device latency.
- A cluster has no disk latency of its own: it is the latency of its VMs. The cause is something the hosts share: the datastore, the array, the fabric, or a setting that differs between hosts.

## Flow
```mermaid
flowchart TD
  S1[1. Worst and 90th percentile VM disk latency] -->|green| E1[Stop: the cluster is not the cause]
  S1 -->|not green| S2[2. What the slow VMs share]
  S2 -.->|one host| TE[ESXi Storage slow]
  S2 -.->|one datastore| TD[Datastore is slow]
  S2 -.->|one VM| TV[VM Storage slow]
  S2 --> S3[3. Load of all hosts on the array]
  S3 --> S4[4. Queue settings equal on every host]
  S4 --> S5[5. Paths and zoning equal on every host]
  S5 --> S6[6. VMFS locking]
  S6 --> S7[7. Work at fixed hours]
  S7 --> S8[8. Storage network: vSAN, NFS, iSCSI]
  S8 -.-> TN[Cluster Network slow]
  S8 --> S9[9. vCenter events]
  S9 --> S10[10. Logs of the hosts side by side]
  S10 --> S11[11. Broadcom KB articles]
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
  click TD "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/datastore/datastore-slow.md" "Datastore is slow" _blank
  click TN "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/cluster-network-slow.md" "Cluster Network slow" _blank
  click TV "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/vm-storage-slow.md" "VM Storage slow" _blank
```

## Checks, in order
1. Worst and 90th percentile VM disk latency (ClusterComputeResource). Read VM Disk Latency among all the virtual disks of the cluster. Depth: row `ClusterComputeResource/Worst VM Disk Latency`. Breadth: row `ClusterComputeResource/90th Percentile VM Disk Latency`, whose limit is lower. Both rows green → stop: the cluster is not the cause. Otherwise note the worst VMs → step 2.
2. What the slow VMs share (ClusterComputeResource). One VM only → [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](vm-storage-slow.md). One host, several datastores → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](esxi-storage-slow.md). One datastore, several hosts → [`vsphere/object-types/datastore/datastore-slow`](../../../object-types/datastore/datastore-slow.md). Several datastores and several hosts: they share the array, the fabric or the storage network → step 3.
3. Load of all hosts on the array (HostSystem, Datastore). Read the device latency (DAVG) of every host: high on all hosts at the same time points to the array ([`vsphere/technology/storage/concepts/esxi-storage-latency-stack`](../concepts/esxi-storage-latency-stack.md)). Add the IOPS and throughput of all hosts and datastores on that array ([`vsphere/technology/storage/metrics/host/datastore`](../metrics/host/datastore.md)). Too many hosts and LUNs together fill the queue of the array, while no single host looks busy. The array then answers busy or queue full, and ESXi must send the IO again. The storage team confirms with the array's own counters. → step 4.
4. Queue settings equal on every host (HostSystem). Compare the queue depth of the adapter and the device, and the throttling that cuts the queue when the array is full. A host without throttling takes the array slots that the others give up. DSNRO also needs the same value on every host ([`vsphere/technology/storage/concepts/esxi-storage-io-path`](../concepts/esxi-storage-io-path.md), section Queues on the path). → step 5.
5. Paths and zoning equal on every host (HostSystem). Every host reaches every LUN through the same number of paths, and with an active-passive array through every storage processor. A host that lacks some makes a VM slow after a move, and can make the LUN jump between processors ([`vsphere/object-types/esxi/configuration/esxi-configuration-review`](../../../object-types/esxi/configuration/esxi-configuration-review.md)). Compare the path policy too. → step 6.
6. VMFS locking (Datastore). A datastore that cannot use hardware-assisted locking (ATS) falls back to SCSI reservations. A reservation locks the whole device for each metadata change, such as a snapshot, a power-on or a file that grows, and every other host waits. `esxcli storage vmfs lockmode list` shows the mode of each datastore. → step 7.
7. Work at fixed hours (Datastore). Plot the latency over several days. A rise at the same time each day points to backup, replication or a background task of the array. Datastore IO that the VMs did not issue shows as LUN IOPS above datastore IOPS ([`vsphere/technology/storage/metrics/host/datastore`](../metrics/host/datastore.md)). → step 8.
8. Storage network (ClusterComputeResource). vSAN, NFS and iSCSI run on Ethernet, so a lost packet is a slow IO. A small loss costs much, because the sender waits before it sends again ([`vsphere/technology/storage/concepts/ip-storage-network-accounting`](../concepts/ip-storage-network-accounting.md)). Error or dropped packets on the storage uplinks, or an MTU that does not match end to end → [`vsphere/technology/network/cluster-network-slow`](../../network/cluster-network-slow.md). Fibre Channel or no errors → step 9.
9. vCenter events (ClusterComputeResource). Search the events of the cluster in the window for a lost path or lost path redundancy, a datastore that lost and restored access, storage migrations, a LUN added or removed, and a change of a storage policy. The chance of a hit is low, because slowness does not typically cause an event. → step 10.
10. Logs of the hosts side by side (HostSystem). A cluster writes no log of its own. Search vmkernel.log of several hosts for the same minute: "performance has deteriorated", device status `D:0x28` (queue full) or `D:0x8` (busy), and `RESERVATION CONFLICT` ([`vsphere/architecture/log-files`](../../../architecture/log-files.md)). The same line on many hosts points to the array or the fabric; on one host, to that host. The chance of a hit is low, because slowness rarely leaves a log line. → step 11.
11. Broadcom KB articles (ClusterComputeResource). Search for "LUN queue depth throttling", "performance has deteriorated" and "storage performance at set times of the day", with the array model, the adapter driver and the firmware versions. The list changes, so it is outside the knowledge base. Broadcom's site holds more performance content than events or logs. It may or may not yield a result.

## Order rationale
- The VMs' latency first, because it scores the cluster.
- What the slow VMs share next: one host or one datastore ends this flow early.
- The array before the settings: it is the one thing that all hosts and datastores share.
- Settings that must be equal on every host, one for each step: queues, paths, locking.
- Work at fixed hours and the storage network after them: both need a longer window or another team.
- Events, logs and KB last. The logs are read side by side, because agreement between hosts is the finding.

## Interpretation
- DAVG high on all hosts at the same minute: the array or the fabric.
- DAVG high on one host only: that host, its adapter or its path.
- Latency at the same hour each day: scheduled work.
- A VM slow on one host and well on another: paths or queue settings that differ.
- Latency on vSAN with dropped packets: the network first.

## Misconceptions
- "No host is busy, so the array is not busy" → the array sees the sum of all hosts.
- "Lowering the queue depth on one host fixes a queue full array" → the other hosts take the free slots. Set all hosts alike, with the storage vendor.
- "The storage network drops only 1% of the packets, so it does not matter" → a small loss costs far more than its share in IOPS.

## Metadata
```yaml
id: vsphere/technology/storage/troubleshooting/cluster-storage-slow
retriever_guide: troubleshooting
scope: vsphere
technology:
- storage
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- ClusterComputeResource
internal_derive:
- vsphere/object-types/cluster/cluster-slow
- vsphere/technology/storage/troubleshooting/esxi-storage-slow
- vsphere/technology/storage/troubleshooting/vm-storage-slow
- vsphere/object-types/datastore/datastore-slow
- vsphere/technology/storage/concepts/esxi-storage-latency-stack
- vsphere/technology/storage/metrics/host/datastore
- vsphere/technology/storage/concepts/esxi-storage-io-path
- vsphere/object-types/esxi/configuration/esxi-configuration-review
- vsphere/technology/storage/concepts/ip-storage-network-accounting
- vsphere/technology/network/cluster-network-slow
- vsphere/architecture/log-files
related:
- vsphere/object-types/cluster/cluster-performance
- vsphere/technology/storage/storage-configuration-review
source:
  document: Knowledge base; vSphere 9.1 documentation (PDF built 2026-11-02); Performance Best Practices for VMware vSphere 9.1 (revision 20260624); Broadcom KB articles listed in the source note
  path: 'project/sources/technology-slow-flows.md > Storage: causes at the cluster; project/sources/technology-slow-flows.md > Log lines; project/sources/technology-slow-flows.md > Known bug search terms'
corrections: []
review_notes:
- 'To check: Section ''Checks, in order'': the order of steps 3 to 8 is Claude''s judgment; no source gives an order.'
- 'To check: Section ''Checks, in order'', step 4 (throttling on every host) comes from a search summary of Broadcom KB 311232, not read in full (https://knowledge.broadcom.com/external/article/311232).'
- 'To check: Section ''Checks, in order'', step 10: the log lines come from search summaries of Broadcom KB 318927 and KB 411299, not read in full (https://knowledge.broadcom.com/external/article/318927, https://knowledge.broadcom.com/external/article/411299).'
status: draft
```
