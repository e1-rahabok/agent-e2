# Cluster Storage slow

## Symptom
- Many VMs of one cluster show high disk latency, or the disk rows of Cluster Performance (%) are yellow or worse.
- Started from the Storage slow step of [`vsphere/object-types/cluster/cluster-slow`](../../../object-types/cluster/cluster-slow.md), or from step 2.1 of [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](esxi-storage-slow.md) when several hosts show the same kernel latency or the same device latency, or from the step Am I alone? of [`vsphere/object-types/datastore/datastore-slow`](../../../object-types/datastore/datastore-slow.md) when several datastores of one array are slow on several hosts.
- A cluster is a set of ESXi hosts and is not performing when its VMs face disk latency, the same definition as a host ([`vsphere/architecture/provider-consumer`](../../../architecture/provider-consumer.md), section ESXi and cluster performing). It has no disk latency of its own: it is the latency of its VMs. The cause is something the hosts share: the datastore, the array, the fabric, or a setting that differs between hosts.

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Worst and 90th percentile VM disk latency"]
  end
  subgraph Cause["2. Cause"]
    S21["2.1 Load of all hosts on the array"]
    S22["2.2 Queue settings equal on every host"]
    S23["2.3 Paths and zoning equal on every host"]
    S24["2.4 VMFS locking"]
    S25["2.5 Work at fixed hours"]
    S26["2.6 Storage network: vSAN, NFS, iSCSI"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S25 ~~~ S26
  S11 -->|not green| S111["1.1.1 What the slow VMs share"]
  S111 -->|one host| TE(["Next object: ESXi Storage slow"])
  S111 -->|several datastores and several hosts, or a host flow found several hosts| Cause
  S26 -->|errors, drops or an MTU mismatch| TN(["Details: Cluster Network slow"])
  click TE "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/esxi-storage-slow.md" "ESXi Storage slow" _blank
  click TN "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/cluster-network-slow.md" "Cluster Network slow" _blank
  class TE,TN detail
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Step 1.1.1 follows 1.1 only. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

### 1. Problem

1.1 Worst and 90th percentile VM disk latency (ClusterComputeResource).
   - Read VM Disk Latency of all the virtual disks of the cluster.
   - For the depth, compare the worst VM with the row `ClusterComputeResource/Worst VM Disk Latency`.
   - For the breadth, compare the 90th percentile with the row `ClusterComputeResource/90th Percentile VM Disk Latency`. This limit is lower than the depth limit.
   - If both rows are green, the storage of the cluster is not the cause. Return to the flow that opened this one.
   - If one or both rows are not green, write down the worst VMs. → step 1.1.1.

1.1.1 What the slow VMs share (ClusterComputeResource).
   - Do this step only when Worst and 90th percentile VM disk latency is not green.
   - If only one VM is slow, open the flow [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](vm-storage-slow.md).
   - If the slow VMs share one host and use several datastores, open the flow → [`vsphere/technology/storage/troubleshooting/esxi-storage-slow`](esxi-storage-slow.md).
   - If the slow VMs share one datastore and run on several hosts, open the flow [`vsphere/object-types/datastore/datastore-slow`](../../../object-types/datastore/datastore-slow.md). If that flow opened this one, use its result and do not open it again: → phase 2.
   - If the slow VMs use several datastores and run on several hosts, they share the array, the fabric or the storage network. → phase 2.
   - If the flow of a host or of a datastore opened this flow, several hosts show the same latency: → phase 2, and do not open either flow again.

### 2. Cause
Do this phase only when What the slow VMs share shows several datastores and several hosts, or when the flow of a host or of a datastore found the same latency on several hosts. Do all the steps, also when one of them finds a cause.

2.1 Load of all hosts on the array (HostSystem, Datastore).
   - Read the device latency (DAVG) of every host. If DAVG is high on all the hosts at the same time, the array or the fabric is a possible cause. If it is high on one host only, that host, its adapter or its path is a possible cause. See [`vsphere/technology/storage/concepts/esxi-storage-latency-stack`](../concepts/esxi-storage-latency-stack.md).
   - Read the kernel latency (KAVG) of every host too, the row flow-esxi-disk-kernel-latency. If KAVG is high on several hosts and DAVG is not, the IO queues inside ESXi on each of them: compare what they share in steps 2.2 and 2.3.
   - Add the IOPS and the throughput of all the hosts and datastores on that array. See [`vsphere/technology/storage/metrics/host/datastore`](../metrics/host/datastore.md).
   - If the sum rose when the latency rose, the load of all the hosts together is a possible cause, also when no single host is busy. Ask the storage team to confirm it with the counters of the array.

2.2 Queue settings equal on every host (HostSystem).
   - Compare these settings on all the hosts: the queue depth of the adapter, the queue depth of the device, and the throttling that cuts the queue when the array is full. See [`vsphere/technology/storage/concepts/esxi-storage-io-path`](../concepts/esxi-storage-io-path.md), section Queues on the path.
   - If one host has no throttling, it takes the array slots that the other hosts give up.
   - If these settings are different between the hosts, advise the VMware admin to set the same values on every host, with the values of the storage vendor.
   - Compare DSNRO between the hosts. It must have the same value on every host.
   - If a VM is slow on one host and well on another, a difference in these settings or in the paths of step 2.3 is a possible cause.
   - If the settings are equal, a difference between the hosts is not the cause. An equal queue depth can still be too small for the load: use KAVG of step 2.1.

2.3 Paths and zoning equal on every host (HostSystem).
   - Compare the number of paths to each LUN between the hosts. It must be the same on every host. With an active-passive array, every host must reach every LUN through every storage processor. See [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](../../../object-types/esxi/configuration/esxi-configuration-review.md).
   - Compare the path policy of the hosts. See [`vsphere/technology/storage/storage-configuration-review`](../storage-configuration-review.md), section Datastore.
   - If a host lacks paths, a VM can become slow after it moves there, and with an active-passive array the LUN can move between the storage processors. This is a possible cause. Advise the VMware admin and the storage team to give every host the same paths and the same policy.
   - If paths and policy are equal on every host, a difference between the hosts is not the cause. An equal policy can still be wrong for the array: compare it with the advice of the array vendor.

2.4 VMFS locking (Datastore).
   - Ask the VMware admin to run `esxcli storage vmfs lockmode list`. It shows the lock mode of each datastore.
   - If a datastore uses SCSI reservations, each change of metadata locks the whole device and every other host waits: a snapshot, a power-on or a file that grows. This is a possible cause when such changes fall in the slow period. Ask the storage team for hardware-assisted locking (ATS). See [`vsphere/technology/storage/storage-configuration-review`](../storage-configuration-review.md), section Datastore.
   - If every datastore uses ATS, locking is not the cause.

2.5 Work at fixed hours (Datastore).
   - Read the latency over several days.
   - If the latency rises at the same time each day, a backup, a replication or a background task of the array is a possible cause. Compare the hour with their schedules. If one matches, advise its owner to move it to a quiet hour. If the latency has no fixed hour, a daily schedule is not the cause. A background task of the array can still run at any hour.
   - Compare the LUN IOPS with the datastore IOPS. If the LUN IOPS is higher, the datastore gets IO that the VMs did not issue. See [`vsphere/technology/storage/metrics/host/datastore`](../metrics/host/datastore.md).

2.6 Storage network (ClusterComputeResource).
   - If the storage is vSAN, NFS or iSCSI, read the error packets and the dropped packets on the storage uplinks, and compare the MTU from end to end.
   - If there are errors or drops, or if the MTU does not match, open the flow → [`vsphere/technology/network/cluster-network-slow`](../../network/cluster-network-slow.md).
   - See [`vsphere/technology/storage/concepts/ip-storage-network-accounting`](../concepts/ip-storage-network-accounting.md).
   - If there are no errors, no drops and no MTU mismatch, the storage network shows no fault. For Fibre Channel, this step does not apply, and it does not clear the fabric.

Return to the parent flow: [`vsphere/object-types/cluster/cluster-slow`](../../../object-types/cluster/cluster-slow.md), the Cluster slow flow. Continue there at What the affected VMs share, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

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
- 'To check: Section ''Checks'': the order of steps 2.1 to 2.6 is Claude''s judgment; no source gives an order.'
- 'To check: Section ''Checks'', step 2.2 (throttling on every host) comes from a search summary of Broadcom KB 311232, not read in full (https://knowledge.broadcom.com/external/article/311232).'
status: draft
```
