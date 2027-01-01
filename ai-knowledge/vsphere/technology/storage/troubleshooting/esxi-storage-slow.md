# ESXi Storage slow

## Symptom
- ESXi disk latency (GAVG) is high on a host, the disk rows of ESXi Performance (%) are yellow or worse, or many VMs on one host or datastore show disk latency.
- The host is not performing when its VMs face disk latency ([`vsphere/architecture/provider-consumer`](../../../architecture/provider-consumer.md), section ESXi and cluster performing). The flow reads that first, then looks for why.
- Entered from [`vsphere/object-types/esxi/esxi-health-check`](../../../object-types/esxi/esxi-health-check.md) (step 2), [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](vm-storage-slow.md) (step 2.1) or [`vsphere/object-types/datastore/datastore-slow`](../../../object-types/datastore/datastore-slow.md) (steps 2.12 and 3.1).

## Flow
```mermaid
flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  subgraph Problem["1. Problem"]
    S11["1.1 Worst VM disk latency, split GAVG into KAVG and DAVG"]
  end
  subgraph Alone["2. Am I alone?"]
    S21["2.1 Am I alone?"]
  end
  subgraph Cause["3. Cause"]
    S31["3.1 Per adapter and path, read and write"]
    S32["3.2 Read vs write"]
    S33["3.3 NVMe memory-tier device"]
    S34["3.4 Path policy and lost paths"]
    S35["3.5 Fabric errors and lost packets"]
    S36["3.6 Driver, firmware and slot"]
  end
  S11 ~~~ S21 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S35 ~~~ S36
  S11 -->|KAVG high| S111["1.1.1 Kernel queue: QAVG and queue depths"]
  S11 -->|DAVG high| S112["1.1.2 Device: array, fabric, HBA"]
  S11 -->|KAVG or DAVG high| Alone
  S21 -->|other hosts affected too| TC(["Next object: Cluster Storage slow"])
  S21 -->|own cause| Cause
  S35 -->|IP storage with drops or errors| TN(["Details: ESXi Network slow"])
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/cluster-storage-slow.md" "Cluster Storage slow" _blank
  click TN "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/esxi-network-slow.md" "ESXi Network slow" _blank
  class TC,TN detail
```

## Checks
Steps such as 3.1 and 3.2 are independent: do them together. Steps 1.1.1 and 1.1.2 follow 1.1 only. If a value is not given, name it and where a person reads it, and do not rule out the cause that it tests.

Do not reopen the flow that opened this one; return to it with the result.

### 1. Problem

1.1 Worst VM disk latency (HostSystem).
   - Read the rows Worst VM Disk Latency and 90th Percentile VM Disk Latency of HostSystem in `catalog/thresholds-performance`.
   - For the depth, use the worst peak among the VMs. Never use the average of the host, because it hides the VM that is slow.
   - For the breadth, use the 90th percentile of the peaks. This limit is lower than the depth limit.
   - Read the throughput of each datastore and each path of the host, and keep it for step 3.1. See [`vsphere/technology/storage/metrics/host/adapter-and-path`](../metrics/host/adapter-and-path.md).
   - Split the total latency (GAVG) into the kernel latency (KAVG) and the device latency (DAVG). See [`vsphere/technology/storage/concepts/esxi-storage-latency-stack`](../concepts/esxi-storage-latency-stack.md).
   - If KAVG is above the catalog row flow-esxi-disk-kernel-latency, → step 1.1.1 and → phase 2.
   - If DAVG is above the catalog row flow-esxi-disk-device-latency, → step 1.1.2 and → phase 2.
   - If both VM Disk Latency rows are green, and KAVG and DAVG are not above their rows, the storage of this host is not the cause. Return to the flow that opened this one.

1.1.1 Kernel queue (HostSystem).
   - Do this step only when Worst VM disk latency shows a high KAVG.
   - Read the queue latency (QAVG) and the queue depth at each level of the stack. See [`vsphere/technology/storage/concepts/esxi-storage-io-path`](../concepts/esxi-storage-io-path.md), section Queues on the path.
   - If KAVG is high and DAVG is low, the IO queues inside ESXi: a queue depth or a saturated adapter is a possible cause. The expected value of a queue depth can still be too small for the load.
   - Read the active commands of the device and of the adapter in esxtop. If they reach the queue depth, that queue is full. See [`vsphere/technology/storage/concepts/esxi-storage-io-path`](../concepts/esxi-storage-io-path.md), section esxtop figures for a device.
   - For a full queue, advise the VMware admin to move load away. Recommend a larger queue depth only with the support of the storage vendor, and equal on every host.
   - If QAVG is high and DAVG is normal on the disks of one VM, an IOPS limit on its virtual disks is a possible cause. See [`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../metrics/virtual-motherboard/iops.md), section IOPS limit.

1.1.2 Device (HostSystem).
   - Do this step only when Worst VM disk latency shows a high DAVG.
   - Ask the storage team for the latency on the array in the slow period.
   - If the latency on the array is low, the cause is the fabric or the HBA configuration. If it is high, the cause is the array.

### 2. Am I alone?
Do this phase only when Worst VM disk latency (step 1.1) finds a high KAVG or a high DAVG.

2.1 Am I alone? (HostSystem).
   - Reading: [`sp5-framework/performance/am-i-alone`](../../../../sp5-framework/performance/am-i-alone.md).
   - Read each of them that is high here on the other hosts of the cluster, same period: the kernel latency (row flow-esxi-disk-kernel-latency) and the device latency (row flow-esxi-disk-device-latency).
   - A group, most hosts, or an outlier: → [`vsphere/technology/storage/troubleshooting/cluster-storage-slow`](cluster-storage-slow.md). The same device latency on several hosts points to the array or the fabric that they share. The same kernel latency points to something they share: the queue settings and the paths that steps 2.2 and 2.3 of Cluster Storage slow compare.
   - A group with a setting in common (queue settings, path policy, driver and firmware) and no cluster flow to open: do phase 3 and read that setting on the affected hosts too.
   - Own cause: → phase 3.

### 3. Cause
Do this phase only when Am I alone? finds that the cause of a high KAVG or a high DAVG is on this host. Do all the steps, also when one of them finds a cause.

3.1 Per adapter and path (HostSystem).
   - Read the latency of each adapter and each path. Read the read latency and the write latency separately. See [`vsphere/technology/storage/metrics/host/adapter-and-path`](../metrics/host/adapter-and-path.md).
   - Use the 95th or 99th percentile. Do not use the maximum.
   - If one adapter or path is slower than the others, it is a possible cause: read steps 3.4 to 3.6 for it. If all are equally slow, no single adapter or path is at fault. This does not clear the adapters: if the kernel latency is high, all of them can be saturated. Say that it is open, and read the queues of step 1.1.1.

3.2 Read vs write (HostSystem).
   - Compare the read latency with the write latency. If only the write latency is high, this is as expected when the reads hit the cache: do not report it as a fault of the host.

3.3 NVMe memory-tier device (HostSystem).
   - If the latency is high and the IO is near zero, the device wakes up from a power-saving state. This wake-up is the cause.
   - Do not discard the reading. Read the NVMe Wait of the VMs that read at that time: it shows how much they waited. See [`vsphere/object-types/vm/vm-performance`](../../../object-types/vm/vm-performance.md), section Memory Wait.

3.4 Path policy and lost paths (HostSystem).
   - Read the path policy of each LUN. Compare it with the advice of the array vendor.
   - If the policy is Fixed on an active-passive array, the hosts can pull the LUN from one controller to the other, and every change of path costs time. This is a possible cause. Advise the VMware admin to set the policy that the array vendor recommends.
   - Read which paths are lost. A lost path leaves its load on the other paths, so it is a possible cause. Ask the storage team to restore it.
   - If every path to a device is down, ESXi retries for 140 seconds by default. The host can answer slowly during that time.
   - Read which dead devices are still mounted. Such a device can slow the other datastores of the host. Advise the VMware admin to remove it from the host when the storage team confirms that it will not return.
   - If none of these is found, this step is not the cause.

3.5 Fabric errors and lost packets (HostSystem).
   - For Fibre Channel, read the invalid words and the CRC errors of each adapter. If they increase on an adapter, a cable, a transceiver or a port is a possible cause. Ask the storage team to test each one.
   - For IP storage (NFS, iSCSI, vSAN), read the drops and errors on the storage uplinks. If there are any, open the flow → [`vsphere/technology/network/esxi-network-slow`](../../network/esxi-network-slow.md).
   - If no counter increases, no cable, transceiver or port shows a fault. This does not clear the fabric: if step 1.1.2 found a low latency on the array, the fabric or the HBA configuration is still the cause.
   - See [`vsphere/technology/storage/concepts/ip-storage-network-accounting`](../concepts/ip-storage-network-accounting.md).

3.6 Driver, firmware and slot (HostSystem).
   - Read the driver and the firmware of the storage adapter as a pair. Compare the pair with the compatibility guide and with the peers in the cluster. See [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](../../../object-types/esxi/configuration/esxi-configuration-review.md).
   - If the pair is not in the guide, report it as a gap to close, and advise the VMware admin to install the pair that the guide lists. If this host has a pair that its faster peers do not have, the pair is a possible cause.
   - Read the bandwidth of the slot and the link speeds along the fabric. Too little bandwidth, or mixed link speeds, is a possible cause when the throughput is near that maximum.
   - Read the power settings in the BIOS. If deep C-states or a low power mode is on, each small IO takes longer. Advise the VMware admin to change the power profile. See [`vsphere/object-types/esxi/configuration/bios-settings`](../../../object-types/esxi/configuration/bios-settings.md).

Return to the parent flow: [`vsphere/object-types/esxi/esxi-slow`](../../../object-types/esxi/esxi-slow.md), the ESXi host is slow flow. Continue there at What the affected VMs share, and the children, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

## Metadata
```yaml
id: vsphere/technology/storage/troubleshooting/esxi-storage-slow
retriever_guide: troubleshooting
scope: vsphere
technology:
- storage
pillar:
- performance
product:
- vsphere
object:
- HostSystem
internal_derive:
- vsphere/technology/storage/concepts/esxi-storage-latency-stack
- vsphere/technology/storage/concepts/esxi-storage-io-path
- vsphere/technology/storage/metrics/host/adapter-and-path
- vsphere/technology/storage/metrics/virtual-motherboard/iops
- vsphere/technology/storage/troubleshooting/cluster-storage-slow
- vsphere/object-types/datastore/datastore-slow
- vsphere/technology/storage/troubleshooting/vm-storage-slow
- vsphere/technology/storage/concepts/ip-storage-network-accounting
- vsphere/technology/network/esxi-network-slow
- vsphere/object-types/esxi/configuration/esxi-configuration-review
- vsphere/object-types/esxi/configuration/bios-settings
- vsphere/architecture/log-files
- vsphere/object-types/esxi/esxi-slow
related:
- vsphere/technology/storage/metrics/host/disk
- vsphere/technology/storage/metrics/host/datastore
- vsphere/tools/vsphere-client/performance-guidance
- vsphere/technology/storage/metrics/datastore/storage-io-control
- sp5-framework/performance/performance-management
source:
  document: Knowledge base; vSphere 9.1 documentation (PDF built 2026-11-02); Performance Best Practices for VMware vSphere 9.1 (revision 20260624)
  path: 'Storage > ESXi > Disk or Device; Storage Adapter & Path; project/sources/technology-slow-flows.md > Storage: causes at the ESXi host; project/sources/technology-slow-flows.md > Events; project/sources/technology-slow-flows.md > Log lines; project/sources/technology-slow-flows.md > Known bug search terms'
corrections: []
review_notes:
- 'To check: Section ''Checks'': the order of steps 3.4 to 3.6 is Claude''s judgment; no source gives an order.'
- 'To check: Section ''Checks'', step 3.4 (a dead device that is still mounted) and step 3.5 (Fibre Channel errors) come from search summaries of Broadcom KB 411299, KB 413619 and KB 395904, not read in full (https://knowledge.broadcom.com/external/article/411299, https://knowledge.broadcom.com/external/article/413619, https://knowledge.broadcom.com/external/article/395904).'
status: draft
```
