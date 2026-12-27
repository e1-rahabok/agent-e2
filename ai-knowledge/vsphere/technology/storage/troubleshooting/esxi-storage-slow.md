# ESXi Storage slow

## Symptom
- ESXi disk latency (GAVG) is high on a host, the disk rows of ESXi Performance (%) are yellow or worse, or many VMs on one host or datastore show disk latency.
- The host is not performing when its VMs face disk latency ([`vsphere/architecture/provider-consumer`](../../../architecture/provider-consumer.md), section ESXi and cluster performing). The flow reads that first, then looks for why.
- Entered from [`vsphere/object-types/esxi/esxi-health-check`](../../../object-types/esxi/esxi-health-check.md) (step 2) or [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](vm-storage-slow.md) (step 2.7).

## Flow
```mermaid
flowchart TD
  subgraph Problem["1. Problem"]
    S11["1.1 Worst VM disk latency, split GAVG into KAVG and DAVG"]
  end
  subgraph Cause["2. Cause"]
    S21["2.1 Per adapter and path, read and write"]
    S22["2.2 Read vs write"]
    S23["2.3 NVMe memory-tier device"]
    S24["2.4 Path policy and lost paths"]
    S25["2.5 Fabric errors and lost packets"]
    S26["2.6 Driver, firmware and slot"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S25 ~~~ S26
  S11 -->|KAVG high| S111["1.1.1 Kernel queue: QAVG and queue depths"]
  S11 -->|DAVG high| S112["1.1.2 Device: array, fabric, HBA"]
  S11 -->|KAVG or DAVG high| Cause
  S112 -->|several hosts| TC["Cluster Storage slow"]
  S25 -->|IP storage with drops or errors| TN["ESXi Network slow"]
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/cluster-storage-slow.md" "Cluster Storage slow" _blank
  click TN "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/esxi-network-slow.md" "ESXi Network slow" _blank
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Step 1.1.1 follows 1.1 only.

### 1. Problem

1.1 Worst VM disk latency (HostSystem).
   - Read the rows Worst VM Disk Latency and 90th Percentile VM Disk Latency of HostSystem in `catalog/thresholds-performance`.
   - For the depth, use the worst peak among the VMs. Never use the average of the host, because it hides the VM that is slow.
   - For the breadth, use the 90th percentile of the peaks. This limit is lower than the depth limit.
   - Read the throughput of each datastore and each path of the host. See [`vsphere/technology/storage/metrics/host/adapter-and-path`](../metrics/host/adapter-and-path.md).
   - Split the total latency (GAVG) into the kernel latency (KAVG) and the device latency (DAVG). See [`vsphere/technology/storage/concepts/esxi-storage-latency-stack`](../concepts/esxi-storage-latency-stack.md).
   - If KAVG is above the catalog row flow-esxi-disk-kernel-latency, → step 1.1.1 and → phase 2.
   - If DAVG is above the catalog row flow-esxi-disk-device-latency, → step 1.1.2 and → phase 2.

1.1.1 Kernel queue (HostSystem).
   - Do this step only when Worst VM disk latency shows a high KAVG.
   - Read the queue latency (QAVG) and the queue depth at each level of the stack. See [`vsphere/technology/storage/concepts/esxi-storage-io-path`](../concepts/esxi-storage-io-path.md), section Queues on the path.
   - If QAVG is high and DAVG is normal on the disks of one VM, an IOPS limit on its virtual disks is a possible cause. See [`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../metrics/virtual-motherboard/iops.md), section IOPS limit.

1.1.2 Device (HostSystem).
   - Do this step only when Worst VM disk latency shows a high DAVG.
   - Read the latency on the array.
   - If the latency on the array is low, the cause is the fabric or the HBA configuration.
   - If several hosts have the same high device latency at the same time, the cause is the array or the fabric that they share. Open the flow → [`vsphere/technology/storage/troubleshooting/cluster-storage-slow`](cluster-storage-slow.md).

### 2. Cause
Do this phase only when Worst VM disk latency shows a high KAVG or a high DAVG. Do all the steps, also when one of them finds a cause.

2.1 Per adapter and path (HostSystem).
   - Read the latency of each adapter and each path. Read the read latency and the write latency separately. See [`vsphere/technology/storage/metrics/host/adapter-and-path`](../metrics/host/adapter-and-path.md).
   - Use the 95th or 99th percentile. Do not use the maximum.

2.2 Read vs write (HostSystem).
   - If only the write latency is high, this is as expected when the reads hit the cache.

2.3 NVMe memory-tier device (HostSystem).
   - If the latency is high and the IO is near zero, the device wakes up from a power-saving state. This wake-up is the cause.
   - Do not discard the reading. Reason: the VMs that read at that time did wait. The NVMe Wait of those VMs shows how much.

2.4 Path policy and lost paths (HostSystem).
   - Read the path policy of each LUN. Compare it with the advice of the array vendor.
   - If the policy is Fixed on an active-passive array, the hosts can pull the LUN from one controller to the other. Every change of path costs time.
   - Find the lost paths. A lost path leaves its load on the other paths.
   - If every path to a device is down, ESXi retries for 140 seconds by default. The host can answer slowly during that time.
   - Find the dead devices that are still mounted. Such a device can slow the other datastores of the host.

2.5 Fabric errors and lost packets (HostSystem).
   - For Fibre Channel, read the invalid words and the CRC errors of each adapter. If they increase on an adapter, suspect a cable, a transceiver or a port.
   - For IP storage (NFS, iSCSI, vSAN), read the drops and errors on the storage uplinks. If there are any, open the flow → [`vsphere/technology/network/esxi-network-slow`](../../network/esxi-network-slow.md).
   - Reason: on IP storage the recovery from a lost packet is slow, so a small loss costs much more than its share. See [`vsphere/technology/storage/concepts/ip-storage-network-accounting`](../concepts/ip-storage-network-accounting.md).

2.6 Driver, firmware and slot (HostSystem).
   - Read the driver and the firmware of the storage adapter as a pair. Compare the pair with the compatibility guide and with the peers in the cluster. See [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](../../../object-types/esxi/configuration/esxi-configuration-review.md).
   - Read the bandwidth of the slot and the link speeds along the fabric. A slot with too little bandwidth, or mixed link speeds, lowers the maximum throughput.
   - Read the power settings in the BIOS. Deep C-states and low power modes add latency to small IO. See [`vsphere/object-types/esxi/configuration/bios-settings`](../../../object-types/esxi/configuration/bios-settings.md).

Return to the parent flow: [`vsphere/object-types/esxi/esxi-slow`](../../../object-types/esxi/esxi-slow.md), the ESXi host is slow flow. Continue there at What the affected VMs share, and the children, the step after its parallel checks. If another Level 3 flow opened this flow, return to that flow instead.

## Order rationale
- The split first: kernel and device latency have different owners, the ESXi host and the array.
- The steps of phase 2 do not depend on each other. A person who does one step at a time follows the numbers.
- Per adapter and path: one bad path hides in the host total.
- Percentiles, not the maximum: one outlier sample is not a host problem.
- Memory-tier devices have a step of their own: their latency pattern looks like a fault and is not.
- Paths, then errors on the wire, then driver and firmware: from the setting that is quickest to read to the change that needs maintenance.

## Interpretation
- KAVG high, DAVG low: queuing inside ESXi; queue depths or a saturated adapter.
- DAVG high, array latency low: the fabric or the HBA configuration.
- DAVG high, array latency high: the array.
- DAVG high on several hosts at once: the array or the fabric, a cluster question.
- Thresholds of the vSphere documentation differ: [`vsphere/tools/vsphere-client/performance-guidance`](../../../tools/vsphere-client/performance-guidance.md).

## Misconceptions
- "Kernel latency should correlate with device latency" → when both are healthy they need not.
- "The maximum latency of the hour shows the problem" → use the 95th or 99th percentile per adapter and path.
- "The log says the device performance has deteriorated, so ESXi has a fault" → ESXi only reports what the device did.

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
- 'To check: Section ''Checks'': the order of steps 2.4 to 2.6 is Claude''s judgment; no source gives an order.'
- 'To check: Section ''Checks'', step 2.4 (a dead device that is still mounted) and step 2.5 (Fibre Channel errors) come from search summaries of Broadcom KB 411299, KB 413619 and KB 395904, not read in full (https://knowledge.broadcom.com/external/article/411299, https://knowledge.broadcom.com/external/article/413619, https://knowledge.broadcom.com/external/article/395904).'
status: draft
```
