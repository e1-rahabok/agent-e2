# Cluster is slow

## Symptom
- Cluster Performance (%) is yellow or worse, or several VMs of one cluster are slow in the same window, with or without contention ([`vsphere/object-types/vm/troubleshooting/vm-slow`](../vm/troubleshooting/vm-slow.md)).
- A cluster is a set of ESXi hosts and is not performing when one of its VMs faces contention, the same definition as a host ([`vsphere/architecture/provider-consumer`](../../architecture/provider-consumer.md), section ESXi and cluster performing). The score says what, and the steps below look for why.
- The cluster KPI quantifies contention, the work that waits. It does not measure speed, the work that runs slower. A cluster can be slow with the KPI green: the VMs run with no Ready or Co-stop, at a lower CPU frequency.
- This flow finds which VMs and which shared cause, of contention or of speed.

## Flow
```mermaid
flowchart TD
  subgraph Entry["1. Alerts"]
    S11["1.1 Active alerts"]
  end
  subgraph Problem["2. Problem"]
    S21["2.1 Cluster Performance (%)"]
    S22["2.2 CPU slow"]
    S23["2.3 Memory slow"]
    S24["2.4 Storage slow"]
    S25["2.5 Network slow"]
  end
  subgraph Cause["3. Cause"]
    S31["3.1 What the affected VMs share, then the child flow"]
    S32["3.2 ESXi power policy of the hosts"]
    S33["3.3 BIOS power profile and C-states"]
    S34["3.4 DRS settings and rules"]
    S35["3.5 EVC mode"]
    S36["3.6 Host differences"]
    S37["3.7 Events and tasks of known impact"]
  end
  subgraph Closing["4. Closing"]
    S41["4.1 Catch-all events and tasks"]
    S42["4.2 Log"]
    S43["4.3 Known bug"]
  end
  S11 ~~~ S21 ~~~ S22 ~~~ S23 ~~~ S24 ~~~ S25 ~~~ S31 ~~~ S32 ~~~ S33 ~~~ S34 ~~~ S35 ~~~ S36 ~~~ S37 ~~~ S41 ~~~ S42 ~~~ S43
  S31 -->|the slow VMs share a host| TA["ESXi host is slow"]
  S31 -->|the slow VMs share a resource pool| TB["Resource pool is slow"]
  click S22 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/cpu/troubleshooting/cluster-cpu-slow.md" "Cluster CPU slow" _blank
  click S23 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/memory/cluster-memory-slow.md" "Cluster Memory slow" _blank
  click S24 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/storage/troubleshooting/cluster-storage-slow.md" "Cluster Storage slow" _blank
  click S25 "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/technology/network/cluster-network-slow.md" "Cluster Network slow" _blank
  click TA "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/esxi/esxi-slow.md" "ESXi host is slow" _blank
  click TB "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/vsphere/object-types/resource-pool/resource-pool-slow.md" "Resource pool is slow" _blank
```

## Checks
Steps such as 2.1 and 2.2 are independent: do them together. Step 2.1 reads a metric. Steps 2.2 to 2.5 each open the flow of one technology. That flow compares the metrics of the technology with the `kpi` rows of `catalog/thresholds-performance`. The depth row is the worst VM. The breadth row is the 90th percentile of the VMs.

### 1. Alerts

1.1 Active alerts (ClusterComputeResource).
   - Read the vCenter alarms and the VCF Operations alerts of the slow period on the cluster, its hosts and its datastores.
   - Read the alerts first. Reason: an alert is event based and the platform has already analyzed it, so it is an easy way to check the past.

### 2. Problem
Do this phase in every case.

2.1 Cluster Performance (%) (ClusterComputeResource).
   - Read Cluster Performance (%), the score of the cluster, and its colour band. See [`vsphere/object-types/cluster/cluster-performance`](cluster-performance.md).

2.2 CPU slow (ClusterComputeResource).
   - Open the flow → [`vsphere/technology/cpu/troubleshooting/cluster-cpu-slow`](../../technology/cpu/troubleshooting/cluster-cpu-slow.md). It reads the worst and the 90th percentile VM CPU Ready and VM CPU Co-stop, the host speed, the inter-host imbalance and the vSAN CPU Ready. It also checks the other CPU causes.

2.3 Memory slow (ClusterComputeResource).
   - Open the flow → [`vsphere/technology/memory/cluster-memory-slow`](../../technology/memory/cluster-memory-slow.md). It reads the worst and the 90th percentile VM Memory Latency, and the memory that the hosts reclaimed. It also checks the memory causes.

2.4 Storage slow (ClusterComputeResource).
   - Open the flow → [`vsphere/technology/storage/troubleshooting/cluster-storage-slow`](../../technology/storage/troubleshooting/cluster-storage-slow.md). It reads the worst and the 90th percentile VM Disk Latency, and finds what the slow VMs share. It also checks the storage causes.

2.5 Network slow (ClusterComputeResource).
   - Open the flow → [`vsphere/technology/network/cluster-network-slow`](../../technology/network/cluster-network-slow.md). It reads the error packets, the dropped packets and the throughput of the hosts. It also checks the network causes.

### 3. Cause
Do this phase in every case. Read the results of phase 2 first.

3.1 What the affected VMs share (ClusterComputeResource).
   - Find out if a few VMs are slow (depth) or many VMs are slow (breadth). Depth and breadth are the two ends of one scale, so a case can be between them.
   - If the depth rows are not green and the breadth rows are green, less than 10% of the VMs are slow, and these worst VMs are the cause. Open the flow of their host → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md), or of their resource pool → [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md).
   - If the breadth rows are not green, find what the slow VMs share before you open another flow: one host, one datastore, one resource pool, one port group or one setting.
   - If the slow VMs share a host, open the flow → [`vsphere/object-types/esxi/esxi-slow`](../esxi/esxi-slow.md).
   - If the slow VMs share a resource pool, open the flow → [`vsphere/object-types/resource-pool/resource-pool-slow`](../resource-pool/resource-pool-slow.md).
   - If all the rows are green and the VMs are still slow, contention is not the reason. Read the host speed in the CPU flow of step 2.2.

3.2 ESXi power policy (HostSystem).
   - Read the power policy of each host. See [`vsphere/technology/cpu/configuration/host-power-management`](../../technology/cpu/configuration/host-power-management.md).
   - If the policy is Low Power, or a Custom policy that lowers the frequency, look at the host speed in the Cluster CPU slow flow. A host speed below the base frequency shows that the policy held the host back.
   - If the policy is Balanced, it is a cause only for a latency-sensitive workload that needs High Performance. Reason: Balanced is the default, and it usually costs little or no performance.
   - Compare the policies of the hosts in the cluster. Hosts with different policies show as one host that is slower than its peers.

3.3 BIOS power profile and C-state settings (HostSystem).
   - Read the power profile and the C-state settings in the BIOS. See [`vsphere/object-types/esxi/configuration/bios-settings`](../esxi/configuration/bios-settings.md) and [`vsphere/technology/cpu/concepts/power-states`](../../technology/cpu/concepts/power-states.md).
   - Reason: a profile that lowers the frequency or puts cores to sleep adds latency.
   - Read the power cap in the management controller. A power cap has the same effect, and it can be set when a power supply has failed. No vendor article confirms this yet (see review_notes).

3.4 DRS settings and rules (ClusterComputeResource).
   - Read the automation level and the migration threshold of DRS. See [`vsphere/object-types/cluster/configuration/cluster-configuration-review`](configuration/cluster-configuration-review.md).
   - Read the VM-host and VM-VM affinity rules. Reason: a rule can hold VMs together or apart.
   - Read the shares of the VMs that are siblings of a resource pool, and find out if the shares are unbalanced.

3.5 EVC mode (ClusterComputeResource).
   - Read the EVC mode of the cluster (Enhanced vMotion Compatibility): Configure, VMware EVC. See [`vsphere/object-types/cluster/configuration/cluster-configuration-review`](configuration/cluster-configuration-review.md), section EVC mode.
   - Read the newest EVC mode that the CPU of each host supports: the property `vCommunity|Configuration|Max EVC` of the host, which the VCF vCommunity Adapter publishes, or `summary.maxEVCModeKey` of the host in the vSphere API. The oldest of these modes is the newest mode that the cluster can have.
   - Compare the EVC mode of the cluster with that mode. The EVC mode of the cluster must not be behind the actual CPU.
   - If the EVC mode of the cluster is behind that mode, raise it. Then power each VM off and on. Reason: a running VM keeps its old mode.
   - If the EVC mode of the cluster equals that mode and some hosts have a newer CPU, the oldest hosts hold the mode down. The VMs on the newer hosts do not see the newer features until the oldest hosts leave the cluster.
   - Find the VMs whose mode is behind the mode of the cluster. In the VMs tab of the cluster, read the column EVC CPU Mode for each slow VM, and compare it with the EVC mode of the cluster.
   - If the column is empty, the VM is powered off and has no EVC mode of its own. It takes the mode of the cluster at power-on.
   - If a powered-on VM is behind, it has an EVC mode of its own, or it keeps the mode that it had at power-on. The column does not tell the two apart while the VM runs.
   - Correct both in one power-off. Agree the time with the owner of the VM, and power the VM off. A restart of the Guest OS is not enough. Then open the VM, Configure, VMware EVC. For a powered-off VM, this pane shows only the EVC mode that is set on the VM itself.
   - If the pane shows an EVC mode, the VM has a mode of its own. Raise it, but not above the mode of the cluster, because the VM then fails to power on. Then power the VM on.
   - If the pane shows that EVC is deactivated, the VM has no mode of its own. Power the VM on. It takes the mode of the cluster.
   - If EVC is off, or the mode equals the CPU of all the hosts, the EVC mode of the cluster is not the cause. A VM that is behind can still be slow.
   - An old EVC mode slows only software that uses a CPU feature that the mode hides, such as encryption that needs AES-NI. If the slow VMs do not run such software, the EVC mode is not the cause.
   - Reason: EVC hides CPU features. EVC does not lower the CPU frequency, so the cluster can be slow for this software with no Ready or Co-stop.

3.6 Host configuration differences (HostSystem).
   - Find storage or networks that are not present on all the hosts. See [`vsphere/object-types/esxi/configuration/esxi-configuration-review`](../esxi/configuration/esxi-configuration-review.md).
   - Compare the BIOS, the power policy, the drivers and the firmware of the hosts.
   - Reason: when the hosts differ, a VM performs differently after a move to another host.

3.7 Events and tasks of known impact (ClusterComputeResource).
   - Search the events and tasks of the cluster for an HA failover or restart, and for a burst of DRS migrations.
   - Search for a host that is in maintenance mode or disconnected, and for a host that lost a path.
   - Compare the time of each event or task with the slow period. Reason: each of these has a documented impact on performance.

### 4. Closing
Do this phase in every case.

4.1 Catch-all events and tasks (ClusterComputeResource).
   - Search the vCenter events and tasks of the slow period for a change that no other step covers. Examples: a change after a vCenter or ESXi update, a cluster reconfiguration, a host that was added or removed.
   - Ask an expert to read the impact of each change.
   - The chance of a hit is low, because slowness rarely leaves an event.

4.2 Log (ClusterComputeResource).
   - A cluster has no log of its own. Search the vCenter Server log for the DRS and HA entries of the cluster in the slow period.
   - Search the HA agent log of the hosts in the slow period.
   - The chance of a hit is low, because slowness rarely leaves a log line.

4.3 Known bug (ClusterComputeResource).
   - Search the Broadcom knowledge base for known bugs of the vCenter and ESXi builds, DRS and HA, and of the driver and firmware versions of the hosts. Add the words of the complaint.
   - If no step found a cause, say that the cause is outside the cluster.

## Order rationale
- The active alerts come first: an alert is event based and the platform has already analyzed it, so it is an easy way to check the past.
- The problem steps are independent: the cluster score, and one step for each technology. The flow of a technology reads its depth and breadth rows.
- Depth and breadth are the two ends of one spectrum, so they are read together with no order between them.
- After the problem steps, the look for what the affected VMs share, before the hand-off to a child flow.
- The settings come next, one for each: the power policy, the BIOS profile, DRS, the EVC mode and the host differences.
- Catch-all events, the log and the knowledge base come last, the same for every object.

## Interpretation
| Finding | Possible cause | Action |
|---|---|---|
| Many VMs affected | VMs that are siblings of a resource pool make pool VMs suffer | Fix the resource pool hierarchy. |
| Many VMs affected | Unbalanced shares: some VMs with large shares | Review shares. |
| Many VMs affected | High ESXi utilization on some hosts | Check imbalance causes: DRS settings, VM-host or VM-VM affinity, resource pools, inconsistent configuration (storage or network not on all hosts). |
| VMs slow, KPI green, no Ready or Co-stop; host frequency far below base | ESXi power policy Low Power or Custom, or a BIOS power profile that holds the CPU at a low frequency | Move the policy back to Balanced, the default, and the BIOS to OS controlled; High Performance only for a workload that needs it; re-read %A/MPERF. |
| One host slower than its peers in the cluster | That host differs in power policy, BIOS profile or firmware | Make the host identical to its peers. |
| VMs with the same software slow, KPI green, frequency normal | EVC mode of the cluster behind the CPU of its hosts | Raise the EVC mode, then power each VM off and on. |
| vSAN CPU Ready | Kernel scheduling | Only changeable through ESXi advanced settings. |
| ESXi error packets | NIC | Check vmnic driver and firmware. |

## Misconceptions
- "The VM runs on a new CPU, so it uses all the features of that CPU" → an old EVC mode hides the newer features until the mode is raised and the VM is powered off and on.
- "Few VMs affected means the cluster is fine" → depth matters: one VM can be badly hit.
- "Cluster Performance (%) is green, so the cluster is not slow" → the KPI measures contention only. A host held at a low frequency runs its VMs slower with no Ready or Co-stop.
- "Cluster utilization is low, so contention cannot come from load" → one hot host is full while the cluster total is low.

## Metadata
```yaml
id: vsphere/object-types/cluster/cluster-slow
retriever_guide: troubleshooting
up_front: 'Cluster Performance (%) is green, so the cluster is not slow'
scope: vsphere
technology:
- cpu
- memory
- storage
- network
- system
pillar:
- performance
product:
- vsphere
- vcf-operations
object:
- ClusterComputeResource
steps:
- step: '1.1'
  phase: entry
  kind: alarm
  alarm: Alerts and alarms of the cluster, its hosts and its datastores in the window
  object: ClusterComputeResource
- step: '2.1'
  phase: problem
  kind: metric
  object: ClusterComputeResource
  metric: Cluster Performance (%)
  test: {compare: the colour bands of Cluster Performance (%)}
- step: '2.2'
  phase: problem
  kind: handoff
  flow: vsphere/technology/cpu/troubleshooting/cluster-cpu-slow
- step: '2.3'
  phase: problem
  kind: handoff
  flow: vsphere/technology/memory/cluster-memory-slow
- step: '2.4'
  phase: problem
  kind: handoff
  flow: vsphere/technology/storage/troubleshooting/cluster-storage-slow
- step: '2.5'
  phase: problem
  kind: handoff
  flow: vsphere/technology/network/cluster-network-slow
- step: '3.1'
  phase: cause
  kind: handoff
  flow: vsphere/object-types/esxi/esxi-slow
  relationship: cluster-esxi
  handoffs:
  - {flow: vsphere/object-types/resource-pool/resource-pool-slow, relationship: cluster-rp}
- step: '3.2'
  phase: cause
  kind: setting
  object: HostSystem
  path: Power.CpuPolicy
  compare: the other hosts of the cluster
- step: '3.3'
  phase: cause
  kind: setting
  object: HostSystem
  path: BIOS power profile and C-state settings
  compare: the other hosts of the cluster
- step: '3.4'
  phase: cause
  kind: setting
  object: ClusterComputeResource
  path: DRS configuration and rules
  compare: the cluster configuration review
- step: '3.5'
  phase: cause
  kind: setting
  object: ClusterComputeResource
  path: summary.currentEVCModeKey, and EVC CPU Mode (column of the VMs tab; runtime.minRequiredEVCModeKey is the nearest property of the vSphere API) for its VMs
  compare: the newest EVC mode that all the hosts support (the oldest summary.maxEVCModeKey of the hosts)
- step: '3.6'
  phase: cause
  kind: setting
  object: HostSystem
  path: Storage and network connectivity, BIOS, drivers and firmware
  compare: the other hosts of the cluster
- step: '3.7'
  phase: cause
  kind: event
  object: ClusterComputeResource
  window: the slow window
  search: HA failover or restart, DRS migrations, host maintenance mode or disconnect, lost path
- step: '4.1'
  phase: closing
  kind: event
  object: ClusterComputeResource
  window: the slow window
  search: a change after a vCenter or ESXi update, a cluster reconfiguration, a host added or removed
- step: '4.2'
  phase: closing
  kind: log
  file: the vCenter Server log (vpxd) for the cluster and the HA agent log of its hosts
  object: ClusterComputeResource
  keywords: DRS and HA entries with the cluster name, in the window
  unlikely: true
- step: '4.3'
  phase: closing
  kind: known-bug
  terms: vCenter and ESXi build, DRS, HA, driver, firmware
  source: Broadcom knowledge base articles (knowledge.broadcom.com)
  then: {nothing found: end}
internal_derive:
- vsphere/technology/cpu/metrics/comparisons/run-vs-used
- vsphere/technology/cpu/configuration/host-power-management
- vsphere/object-types/esxi/configuration/bios-settings
- vsphere/technology/cpu/concepts/power-states
- vsphere/tools/esxtop/cpu
- vsphere/object-types/esxi/configuration/esxi-configuration-review
- vsphere/object-types/cluster/concepts/cluster-utilization-vs-contention
- vsphere/object-types/cluster/cluster-performance
- vsphere/object-types/vm/troubleshooting/vm-slow
- vsphere/technology/cpu/metrics/cluster/inter-host-imbalance
- vsphere/object-types/cluster/models/cluster-risk
- vsphere/object-types/cluster/configuration/cluster-configuration-review
- sp5-framework/observability/aggregation
- vsphere/object-types/esxi/esxi-slow
- vsphere/object-types/resource-pool/resource-pool-slow
- vsphere/technology/memory/cluster-memory-slow
- vsphere/technology/storage/troubleshooting/cluster-storage-slow
- vsphere/technology/network/cluster-network-slow
related:
- vsphere/architecture/log-files
- sp5-framework/performance/performance-management
- vsphere/object-types/cluster/cluster-performance-health-check
source:
  document: Knowledge base; VMware vSphere 9.1 product documentation (PDF built 2026-11-02; the copyright page carries no revision number), pp. 649-657; VMware EVC performance white paper (ESXi 5.1)
  path: Provider Objects > Performance > Cluster Performance (%) > Troubleshooting; project/sources/evc-fault-tolerance-disk-extension.md
corrections: []
review_notes:
- "Step 3.5: the vSphere API reference calls runtime.minRequiredEVCModeKey a general indicator of the CPU features that the VM uses: the EVC mode with the fewest features that could admit the VM. Compare it with the column EVC CPU Mode in the lab, for a VM with an EVC mode of its own and for a VM that kept an old mode"
- 'To check: step 3.2, a power cap in the host''s management controller. Source to read in full and cite: Broadcom KB article "All hosts are running at a reduced CPU clock speed" (https://knowledge.broadcom.com/external/article/431738, found by search on 2026-12-21; the page did not load for the fetch, so it is not read). Then add the cause to vsphere/technology/cpu/configuration/host-power-management with its version and date.'
status: draft
```
