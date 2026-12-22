# ESXi Storage slow

## Symptom
- ESXi disk latency (GAVG) is high on a host, the disk rows of ESXi Performance (%) are yellow or worse, or many VMs on one host or datastore show disk latency.
- Entered from [`vsphere/object-types/esxi/esxi-health-check`](../../../object-types/esxi/esxi-health-check.md) (step 3) or [`vsphere/technology/storage/troubleshooting/vm-storage-slow`](vm-storage-slow.md) (step 9).

## Flow
```mermaid
flowchart TD
  S1[1. Worst VM disk latency, split GAVG into KAVG and DAVG] -->|KAVG high| S2[2. QAVG and queue depths]
  S1 -->|DAVG high| S3[3. Array, fabric, HBA]
  S2 --> S4[4. Per adapter and path, read and write]
  S3 --> S4
  S4 --> S5[5. Read vs write]
  S5 --> S6[6. NVMe memory-tier device?]
  S6 --> S7[7. Path policy and lost paths]
  S7 --> S8[8. Fabric errors and lost packets]
  S8 --> S9[9. Driver, firmware and slot]
  S9 --> S10[10. vCenter events]
  S10 --> S11[11. ESXi log]
  S11 --> S12[12. Broadcom KB articles]
  S3 -.->|several hosts| TC[Cluster Storage slow]
  S8 -.->|IP storage| TN[ESXi Network slow]
  click TC "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/cluster-storage-slow.md" "Cluster Storage slow" _blank
  click TN "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/esxi-network-slow.md" "ESXi Network slow" _blank
```

## Checks, in order
1. Worst VM disk latency, then split GAVG into KAVG and DAVG (HostSystem). Read the rows Worst VM Disk Latency and 90th Percentile VM Disk Latency of HostSystem in `catalog/thresholds-performance`: depth is the worst peak among the VMs, never the host average, which hides the VM that suffers; breadth is the 90th percentile of the peaks, and its limit is lower than the depth limit. Read the throughput of each datastore and path of the host too ([`vsphere/technology/storage/metrics/host/adapter-and-path`](../metrics/host/adapter-and-path.md)). Split GAVG into KAVG and DAVG ([`vsphere/technology/storage/concepts/esxi-storage-latency-stack`](../concepts/esxi-storage-latency-stack.md)). KAVG above its flow test (catalog row flow-esxi-disk-kernel-latency) → step 2. DAVG above its flow test (flow-esxi-disk-device-latency) → step 3.
2. Kernel queue (HostSystem). QAVG and the queue depths at each level of the stack ([`vsphere/technology/storage/concepts/esxi-storage-io-path`](../concepts/esxi-storage-io-path.md), section Queues on the path). High QAVG with normal DAVG on the disks of one VM can be an IOPS limit on its virtual disks ([`vsphere/technology/storage/metrics/virtual-motherboard/iops`](../metrics/virtual-motherboard/iops.md), section IOPS limit). → step 4.
3. Device (HostSystem). DAVG high: check the array. Array latency low: the fabric or HBA configuration. Several hosts show the same device latency at the same time: the array or the fabric they share → [`vsphere/technology/storage/troubleshooting/cluster-storage-slow`](cluster-storage-slow.md). → step 4.
4. Per adapter and path (HostSystem) ([`vsphere/technology/storage/metrics/host/adapter-and-path`](../metrics/host/adapter-and-path.md)). Read and write latency separately. Use the 95th or 99th percentile, not the maximum. → step 5.
5. Read vs write (HostSystem). Write-only latency is expected when reads hit cache. → step 6.
6. NVMe memory-tier device (HostSystem). High latency at near-zero IO is a wake-up from a power-saving state: the cause, not a reason to discard the reading. The VMs that read then did wait; their NVMe Wait shows how much. → step 7.
7. Path policy and lost paths (HostSystem). The policy of each LUN against the advice of the array vendor. Fixed on an active-passive array can make hosts pull the LUN from one controller to the other, and every change of path costs time. A lost path leaves its load on the others. When every path to a device is down, ESXi retries for 140 seconds by default, and the host can answer slowly in that time. A dead device that is still mounted can slow the other datastores of the host. → step 8.
8. Fabric errors and lost packets (HostSystem). Fibre Channel: invalid words and CRC errors that rise on an adapter point to a cable, a transceiver or a port. IP storage (NFS, iSCSI, vSAN): a lost packet costs far more than its share, because the recovery is slow ([`vsphere/technology/storage/concepts/ip-storage-network-accounting`](../concepts/ip-storage-network-accounting.md)); drops or errors on the storage uplinks → [`vsphere/technology/network/esxi-network-slow`](../../network/esxi-network-slow.md). → step 9.
9. Driver, firmware and slot (HostSystem). The driver and the firmware of the storage adapter as a pair, against the compatibility guide and the peers in the cluster ([`vsphere/object-types/esxi/configuration/esxi-configuration-review`](../../../object-types/esxi/configuration/esxi-configuration-review.md)). A slot with too little bandwidth, or mixed link speeds along the fabric, lowers the ceiling. Deep C-states and low power modes add latency to small IO ([`vsphere/object-types/esxi/configuration/bios-settings`](../../../object-types/esxi/configuration/bios-settings.md)). → step 10.
10. vCenter events (HostSystem). Search the events of the host in the window for a lost path (`esx.problem.storage.redundancy.degraded`), a lost datastore heartbeat (`esx.problem.vmfs.heartbeat.timedout`) and its recovery, and a rescan or a new LUN. The chance of a hit is low, because slowness does not typically cause an event. → step 11.
11. ESXi log (HostSystem). Search vmkernel.log for "performance has deteriorated", which gives the average and the new latency of a device; device status `D:0x28` (queue full) or `D:0x8` (busy); and "state in doubt", a command with no answer in time ([`vsphere/architecture/log-files`](../../../architecture/log-files.md)). ESXi reports the slow device in these lines; it does not cause it. The chance of a hit is low, because slowness rarely leaves a log line. → step 12.
12. Broadcom KB articles (HostSystem). Search for "performance has deteriorated", "queue depth" and "path failover latency", with the adapter driver, the firmware and the array model. The list changes, so it is outside the knowledge base. Broadcom's site holds more performance content than events or logs. It may or may not yield a result.

## Order rationale
- The split first: kernel and device latency have different owners, the ESXi host and the array.
- Per adapter and path after the split: one bad path hides in the host total.
- Percentiles, not the maximum: one outlier sample is not a host problem.
- Memory-tier devices after the split: their latency pattern looks like a fault and is not.
- Paths, then errors on the wire, then driver and firmware: from the setting that is quickest to read to the change that needs maintenance.
- Events, log and KB last: they add what the counters do not show.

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
- 'To check: Section ''Checks, in order'': the order of steps 7 to 9 is Claude''s judgment; no source gives an order.'
- 'To check: Section ''Checks, in order'', step 7 (a dead device that is still mounted), step 8 (Fibre Channel errors) and steps 10 and 11 (events and log lines) come from search summaries of Broadcom KB 411299, KB 413619, KB 395904, KB 318927 and KB 1022026, not read in full (https://knowledge.broadcom.com/external/article/411299, https://knowledge.broadcom.com/external/article/413619, https://knowledge.broadcom.com/external/article/395904).'
status: draft
```
